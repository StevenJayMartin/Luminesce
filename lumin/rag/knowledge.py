"""
Luminesce RAG - Knowledge Ingestion
"""

from .database import store_knowledge_with_embedding
from .embeddings import embed_text
from .vector_store import rebuild_index


def ingest_knowledge(
    project: str,
    content: str,
    source_type: str = "worker",
    source: str = "",
):
    """Persist knowledge atomically and refresh FAISS."""

    # Generate the embedding before opening a database transaction.
    vector = embed_text(content)

    # Store knowledge and embedding together.
    record_id = store_knowledge_with_embedding(
        project=project,
        content=content,
        vector=vector,
        source_type=source_type,
        source=source,
    )

    # FAISS remains a rebuildable index.
    rebuild_index()

    return record_id