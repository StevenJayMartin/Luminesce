"""
Luminesce RAG API v2

Local API for persistent knowledge ingestion and retrieval.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .database import initialize
from .knowledge import ingest_knowledge
from .vector_store import rebuild_index, search_knowledge


app = FastAPI(title="Luminesce RAG API", version="2.0")


class KnowledgeRequest(BaseModel):
    project: str = Field(min_length=1)
    content: str = Field(min_length=1)
    source_type: str = "worker"
    source: str = ""


class SearchRequest(BaseModel):
    project: str = Field(min_length=1)
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)


@app.on_event("startup")
def startup():
    initialize()
    rebuild_index()


@app.get("/health")
def health():
    return {"status": "ok", "service": "luminesce-rag"}


@app.post("/knowledge")
def add_knowledge_endpoint(req: KnowledgeRequest):
    try:
        record_id = ingest_knowledge(
            project=req.project,
            content=req.content,
            source_type=req.source_type,
            source=req.source,
        )

        return {
            "status": "stored",
            "id": record_id,
            "project": req.project,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


@app.post("/search")
def search_endpoint(req: SearchRequest):
    try:
        results = search_knowledge(
            query=req.query,
            project=req.project,
            k=req.limit,
        )

        return {
            "project": req.project,
            "results": results,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )