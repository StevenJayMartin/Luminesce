import requests
from fastapi import APIRouter, Depends
from fastapi import UploadFile, File

import lumin.ui.web.models.state as state

router = APIRouter()

# Dependency providers
def get_config(config=Depends(lambda: None)):
    # The lambda is replaced by app dependency injection
    return config

def get_memory_engine(semantic_memory=Depends(lambda: None)):
    return semantic_memory

def get_stt(stt=Depends(lambda: None)):
    return stt

# ------------------------------------------------------------
# /api/models
# ------------------------------------------------------------
@router.get("/api/models")
def list_models(config: dict = Depends(get_config)):
    try:
        r = requests.get(f"{config['ollama']['url']}/api/tags")
        data = r.json()
        models = [m.get("name") for m in data.get("models", [])]
        return {"models": models}
    except Exception as e:
        return {"models": [], "error": str(e)}

# ------------------------------------------------------------
# /api/personalities
# ------------------------------------------------------------
@router.get("/api/personalities")
def list_personalities(config: dict = Depends(get_config)):
    personalities = config.get("personalities", {})
    model_map = config.get("model_personality_map", {})
    
    current_model = state.current_model
    
    current_personality = model_map.get(current_model, "default")

    personality_list = [
        {"id": name, "name": name.capitalize()}
        for name in personalities.keys()
    ]

    return {
        "personalities": personality_list,
        "current_model": current_model,
        "current_personality": current_personality,
        "model_personality_map": model_map,
    }

# ------------------------------------------------------------
# /api/model-info
# ------------------------------------------------------------
@router.get("/api/model-info")
def model_info(config: dict = Depends(get_config)):
    
    info = {
    "model": state.current_model,
    "backend": config["ollama"]["url"],
}
    try:
        r = requests.get(f"{config['ollama']['url']}/api/ps")
        ps = r.json()
        info["running"] = ps.get("models", [])
    except Exception as e:
        info["running_error"] = str(e)

    return info

# ------------------------------------------------------------
# /api/semantic-status
# ------------------------------------------------------------
@router.get("/api/semantic-status")
def semantic_status(
    config: dict = Depends(get_config),
    semantic_memory = Depends(get_memory_engine)
):
    # Count total stored items across all sessions
    total_items = sum(len(items) for items in semantic_memory.mem.values())

    return {
        "active": True,
        "embedding_model": config["ollama"].get(
            "embedding_model",
            config["ollama"]["model"]
        ),
        "stored_items": total_items,
    }

# ------------------------------------------------------------
# /api/memory/{session_id}
# ------------------------------------------------------------
@router.get("/api/memory/{session_id}")
def get_memory(
    session_id: str,
    semantic_memory = Depends(get_memory_engine)
):
    return {"memory": semantic_memory.mem.get(session_id, [])}

# ------------------------------------------------------------
# /api/transcribe STT
# ------------------------------------------------------------
@router.post("/api/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(...),
    stt = Depends(get_stt)
):
    text = stt.transcribe(
        await audio.read()
    )

    return {
        "transcript": text
    }