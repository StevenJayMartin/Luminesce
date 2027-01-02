
import json
import uuid
import logging
import requests
from fastapi import WebSocket, WebSocketDisconnect
from .personality import load_personality_prompt
from .classifier import classify_memory
from .reasoning import run_reasoning_module
from .web_search import search_web
from .semantic_memory import LuminSemanticMemory
import lumin.ui.web.models.state as state

logger = logging.getLogger("uvicorn.error")

def retrieve_project_knowledge(
    config: dict,
    project: str,
    query: str,
) -> str:
    """Retrieve project-specific knowledge from the local RAG service."""

    if not project:
        return ""

    try:

        rag_config = config.get("rag", {})

        if not rag_config.get("enabled", False):
            return ""

        rag_url = rag_config.get("url", "").rstrip("/")

        if not rag_url:
            return ""

        response = requests.post(
            f"{rag_url}/search",
            json={
                "project": project,
                "query": query,
                "limit": 5,
            },
            timeout=10,
        )

        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])

        logger.info(
            "RAG SEARCH project=%s records=%d",
            project,
            len(results),
        )

        if not results:
            return ""

        lines = ["\nRelevant project knowledge:\n"]

        for record in results:
            content = record.get("content", "")
            if content:
                lines.append(f"- {content}\n")

        return "".join(lines)

    except (requests.RequestException, ValueError) as error:
        logger.warning(
            "RAG SEARCH FAILED project=%s error_type=%s",
            project,
            type(error).__name__,
        )
        return ""

async def chat_ws(
    ws: WebSocket,
    config: dict,
    paths: dict,
    semantic_memory: LuminSemanticMemory,
):
    await ws.accept()

    session_id = str(uuid.uuid4())
    state.conversations[session_id] = []
    semantic_memory.init_session(session_id)

    await ws.send_json({
        "session": session_id,
        "reply": "Connected. Ask me anything.",
        "reasoning": {"thought": "Session initialized.", "intent": "none", "plan": [], "decision": "none"},
        "stream": False,
    })

    try:


        while True:
            data = await ws.receive_json()

            logger.info(
                "CHAT REQUEST session=%s project=%s text_chars=%d",
                session_id,
                data.get("project") or "general",
                len(data.get("text", "")),
            )

            web_search = data.get("web_search", False)

            print(f"WEB_SEARCH={web_search}")

            text = data.get("text", "").strip()

            if not text:
                continue

            web_context = ""

            if web_search:
                web_context = search_web(text)

                print("=" * 60)
                print("WEB CONTEXT:")
                print(web_context)
                print("=" * 60)

            if config.get("reasoning", {}).get("enabled", True):
                reasoning = run_reasoning_module(
                    config,
                    text
                )
            else:
                reasoning = {
                    "thought": "Reasoning disabled",
                    "intent": "none",
                    "plan": [],
                    "decision": "respond"
                }

            print("REASONING:")
            print(json.dumps(reasoning, indent=2))

            model_name = state.current_model

            personality_name = state.current_personality

            personality_prompt = load_personality_prompt(
                config,
                paths["prompts"],
                personality_name
            )

            print(f"Using model: {model_name}")

            classified = classify_memory(config, text)
            if classified:
                semantic_memory.add(
                    session_id,
                    type=classified.get("type", "observation"),
                    key=classified.get("key"),
                    value=classified.get("value") or text,
                    text=text,
                )
            else:
                semantic_memory.add(
                    session_id,
                    type="observation",
                    key=None,
                    value=text,
                    text=text,
                )

            if "what is my name" in text.lower():
                state.conversations[session_id].append({"role": "user", "content": text})
                recalled = semantic_memory.recall(
                    session_id,
                    query="user name",
                    type="user_profile",
                    key="name",
                    top_k=1,
                )
                if recalled:
                    reply = f"Your name is {recalled[0]['value']}."
                else:
                    reply = "I’m not confident I know your name yet."
                state.conversations[session_id].append({"role": "assistant", "content": reply})
                await ws.send_json({
                    "session": session_id,
                    "reply": reply,
                    "reasoning": {"thought": "Name recall", "intent": "recall_name", "plan": [], "decision": "respond"},
                    "stream": False,
                })
                continue

            state.conversations[session_id].append({"role": "user", "content": text})

            memory_context = semantic_memory.build_context(session_id)

            project = data.get("project", "").strip()

            rag_context = retrieve_project_knowledge(
                config,
                project,
                text,
            )

            print("=" * 60)
            print("WEB CONTEXT:")
            print(web_context)
            print("=" * 60)

            transcript = (
                personality_prompt.strip()
                + "\n\n"
                + memory_context
                + web_context
                + rag_context
                + "\nConversation:\n"
            )

            for m in state.conversations[session_id][-8:]:
                transcript += f"{m['role'].capitalize()}: {m['content']}\n"
            transcript += "Assistant:"

            print("=" * 60)
            print(f"Messages: {len(state.conversations[session_id])}")
            print(f"Memory Context Length: {len(memory_context)}")
            print(f"Transcript Length: {len(transcript)}")

            for m in state.conversations[session_id][-8:]:
                print(
                    f"{m['role']} chars={len(m['content'])}"
                )

            print("=" * 60)

            payload = {
                "model": model_name,
                "prompt": transcript,
                "stream": True,
            }

            try:
                r = requests.post(
                    f"{config['ollama']['url']}/api/generate",
                    json=payload,
                    stream=True,
                )

                full_reply = ""

                for line in r.iter_lines():

                    if not line:
                        continue

                    try:
                        chunk = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue

                    if chunk.get("done"):
                        print("OLLAMA DONE")
                        break

                    token = chunk.get("response", "")

                    if not token:
                        continue

                    full_reply += token

                    await ws.send_json({
                        "session": session_id,
                        "reply": token,
                        "stream": True,
                    })


                # --------------------------------------------------
                # Finalize response
                # --------------------------------------------------

                state.conversations[session_id].append({
                    "role": "assistant",
                    "content": full_reply
                })

                await ws.send_json({
                    "session": session_id,
                    "reply": "",
                    "reasoning": reasoning,
                    "stream": False,
                })

            except Exception as e:
                print(f"CHAT ERROR: {e}")

                await ws.send_json({
                    "session": session_id,
                    "reply": f"Error contacting model: {e}",
                    "stream": False,
                })

    except WebSocketDisconnect:
        pass
    finally:
        state.conversations.pop(session_id, None)

