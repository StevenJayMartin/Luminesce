"""
Luminesce RAG - Persistent FAISS Vector Store

SQLite is authoritative.
FAISS is a rebuildable search index.
"""

import os
import threading
from pathlib import Path

import faiss
import numpy as np

from .database import connect
from .embeddings import embed_text


DIM = 768

STORAGE = Path("/mnt/luminesce-knowledge")
INDEX_PATH = STORAGE / "faiss" / "knowledge.index"

_lock = threading.RLock()
_index = None
_record_ids = []


def check_storage():
    """Verify that the knowledge SSD is mounted."""

    if not STORAGE.is_mount():
        raise RuntimeError(
            f"Knowledge SSD is not mounted: {STORAGE}"
        )


def rebuild_index():
    """Reconstruct FAISS from persistent SQLite embeddings."""

    global _index, _record_ids

    with _lock:
        check_storage()

        new_index = faiss.IndexFlatL2(DIM)
        new_ids = []

        with connect() as db:
            rows = db.execute("""
                SELECT e.knowledge_id, e.vector
                FROM embeddings e
                JOIN knowledge k ON k.id = e.knowledge_id
                WHERE e.dimensions = ?
                  AND e.model = ?
                ORDER BY e.knowledge_id
            """, (DIM, "nomic-embed-text")).fetchall()

        for record_id, blob in rows:
            vector = np.frombuffer(
                blob, dtype=np.float32
            )

            if vector.shape != (DIM,):
                raise ValueError(
                    f"Invalid dimensions for {record_id}"
                )

            if not np.isfinite(vector).all():
                raise ValueError(
                    f"Invalid embedding for {record_id}"
                )

            new_index.add(vector.reshape(1, DIM))
            new_ids.append(record_id)

        temporary = INDEX_PATH.with_suffix(".tmp")

        try:
            faiss.write_index(new_index, str(temporary))
            os.replace(temporary, INDEX_PATH)
        finally:
            temporary.unlink(missing_ok=True)

        _index = new_index
        _record_ids = new_ids

        return _index.ntotal


def load_index():
    """Initialize the index from authoritative SQLite data."""

    return rebuild_index()


def search_knowledge(query: str, project: str, k: int = 5):
    """Find relevant knowledge within one project."""

    if not query.strip() or not project.strip():
        raise ValueError("Query and project are required")

    k = max(1, min(int(k), 20))

    with _lock:
        if _index is None:
            rebuild_index()

        if _index.ntotal == 0:
            return []

        vector = np.asarray(
            embed_text(query), dtype=np.float32
        ).reshape(1, -1)

        if vector.shape != (1, DIM):
            raise ValueError("Invalid query dimensions")

        if not np.isfinite(vector).all():
            raise ValueError("Invalid query embedding")

        # Search all indexed vectors, then select
        # authorized project-specific matches.
        distances, indices = _index.search(
            vector, _index.ntotal
        )

        results = []

        with connect() as db:
            db.row_factory = __import__("sqlite3").Row

            for idx, distance in zip(
                indices[0], distances[0]
            ):
                if idx < 0:
                    continue

                record_id = _record_ids[int(idx)]

                row = db.execute("""
                    SELECT *
                    FROM knowledge
                    WHERE id = ? AND project = ?
                """, (record_id, project)).fetchone()

                if row is None:
                    continue

                result = dict(row)
                result["distance"] = float(distance)
                results.append(result)

                if len(results) >= k:
                    break

        return results
