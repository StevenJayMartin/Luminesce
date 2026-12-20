# Architecture Overview

Luminesce is a local-AI assistant centered on a **FastAPI Web UI**. Its primary design is to enhance model prompts with useful context rather than require an intent router and tool registry for every request.

## High-Level Flow

```text
User (browser)
    |
    v
FastAPI Web UI
    |-- Text chat
    |-- Speech input (Vosk STT)
    |-- Speech output (Melo/VITS ONNX TTS)
    |-- Image upload / vision requests
    |
    v
Prompt assembly (conversation + relevant context)
    |-- Semantic memory
    |-- Local RAG / FAISS retrieval
    |-- Web search / retrieved material (when enabled)
    |
    v
Ollama (local language or vision model)
    |
    v
Response to browser (text and optional speech)
```

This is a **conceptual diagram**, not a statement that every feature runs for every request. Context sources are used when applicable and available.

## Main Components

### FastAPI Web UI

The primary user interface for Luminesce. It handles browser interaction, model selection, chat, and the user-facing speech and image workflows. The exact API endpoints and transport should be checked against the current server code.

### Ollama Models

Locally hosted language and vision models used for responses and, where appropriate, interpreting uploaded images. Installed model choices vary by host.

### Prompt Assembly and Context

The application can augment a prompt using conversation history and available external context:

- **Semantic memory:** stored information relevant to the conversation.
- **Local RAG / FAISS:** retrieved passages from an ingested document collection.
- **Web search:** external search material, when explicitly enabled or requested.

These are supporting context sources, not necessarily separate tool calls orchestrated through an intent router.

### Speech Input: Vosk

Speech-to-text (STT) for microphone input. Browser microphone access also requires client-side permissions and, for LAN HTTP testing, a secure-context solution.

### Speech Output: Melo/VITS ONNX

Text-to-speech (TTS) using the project's ONNX implementation. **Piper is not the active TTS implementation** and should not appear in current installation instructions.

### Vision

Uploaded images can be passed through the application's vision workflow to a selected compatible local model.

## Legacy Components and Migration Scope

Earlier versions included a **Textual TUI**, **intent router**, **tool registry**, and **MCP tooling**. These should not be presented as the primary Web UI architecture.

The old TUI may remain useful as a reference implementation. Review its tools, RAG, MCP, web-reading, and weather integrations individually before deciding whether to adapt them to the Web UI or repurpose them for a batch crawler. Do not assume those features are already integrated into the Web UI.

## Typical Request Flow

1. The user submits text, speech, or an image through the browser.
2. Speech input, if used, is transcribed through Vosk.
3. Luminesce prepares the conversation and relevant context from enabled sources.
4. The selected Ollama model generates a response, including vision interpretation when applicable.
5. The Web UI presents the response and may generate speech through the Melo/VITS ONNX path.

## Implementation Notes to Verify Against Code

- FastAPI routes and streaming transport.
- Which context sources are presently enabled, and when they are queried.
- Exact image-processing and model-selection paths.
- Speech model paths, environment variables, and runtime dependencies.
- Whether any older router, MCP, or TUI modules are still imported by the Web UI.

See the project installation and configuration docs for operational setup. Keep this file focused on the current architecture, updating it when actual Web UI behavior changes.
