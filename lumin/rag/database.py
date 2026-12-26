"""
Luminesce RAG - Persistent Knowledge Database

SQLite storage for project-specific knowledge.
FAISS indexing is handled separately.
"""

import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

DB_PATH = Path(
    "/mnt/luminesce-knowledge/metadata/knowledge.db"
)


def connect():
    """Open the persistent knowledge database."""

    if not Path("/mnt/luminesce-knowledge").is_mount():
        raise RuntimeError(
            "Luminesce knowledge SSD is not mounted"
        )

    return sqlite3.connect(DB_PATH, timeout=30)


def initialize():
    """Create the database schema if necessary."""

    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS knowledge (
                id TEXT PRIMARY KEY,
                project TEXT NOT NULL,
                content TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source TEXT,
                status TEXT NOT NULL DEFAULT 'unverified',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_knowledge_project
            ON knowledge(project)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                knowledge_id TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                dimensions INTEGER NOT NULL,
                vector BLOB NOT NULL,
                FOREIGN KEY (knowledge_id)
                    REFERENCES knowledge(id)
                    ON DELETE CASCADE
            )
        """)


def add_knowledge(
    project: str,
    content: str,
    source_type: str,
    source: str = "",
    status: str = "unverified"
):
    """Store a new knowledge record."""

    if not project.strip() or not content.strip():
        raise ValueError("Project and content are required")
    
    # Reuse existing knowledge within the same project.
    with connect() as db:
        row = db.execute("""
            SELECT id FROM knowledge
            WHERE project = ? AND content = ?
            LIMIT 1
        """, (project, content)).fetchone()

        if row:
            return row[0]

    record_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    with connect() as db:
        db.execute("""
            INSERT INTO knowledge (
                id, project, content,
                source_type, source, status,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record_id,
            project,
            content,
            source_type,
            source,
            status,
            now,
            now
        ))

    return record_id


def get_knowledge(record_id: str, project: str):
    """Retrieve one record within its project."""

    with connect() as db:
        db.row_factory = sqlite3.Row

        row = db.execute("""
            SELECT * FROM knowledge
            WHERE id = ? AND project = ?
        """, (record_id, project)).fetchone()

        return dict(row) if row else None


def save_embedding(knowledge_id: str, vector, model="nomic-embed-text"):
    """Persist an embedding linked to a knowledge record."""

    vec = np.asarray(vector, dtype=np.float32)

    if vec.shape != (768,) or not np.isfinite(vec).all():
        raise ValueError("Expected 768 finite embedding values")

    with connect() as db:
        if db.execute(
            "SELECT 1 FROM knowledge WHERE id = ?",
            (knowledge_id,)
        ).fetchone() is None:
            raise ValueError("Knowledge record does not exist")

        db.execute("""
            INSERT OR REPLACE INTO embeddings
            (knowledge_id, model, dimensions, vector)
            VALUES (?, ?, ?, ?)
        """, (
            knowledge_id,
            model,
            768,
            vec.tobytes()
        ))


def get_embedding(knowledge_id: str):
    """Retrieve a stored embedding."""

    with connect() as db:
        row = db.execute("""
            SELECT dimensions, vector
            FROM embeddings
            WHERE knowledge_id = ?
        """, (knowledge_id,)).fetchone()

    if row is None:
        return None

    dimensions, blob = row

    if dimensions != 768 or len(blob) != dimensions * 4:
        raise ValueError("Stored embedding has invalid dimensions")

    return np.frombuffer(blob, dtype=np.float32).copy()


def store_knowledge_with_embedding(
    project: str,
    content: str,
    vector,
    source_type: str = "worker",
    source: str = "",
    status: str = "unverified",
    model: str = "nomic-embed-text",
):
    """Atomically store knowledge and its embedding."""

    if not project.strip() or not content.strip():
        raise ValueError("Project and content are required")

    vec = np.asarray(vector, dtype=np.float32)

    if vec.shape != (768,) or not np.isfinite(vec).all():
        raise ValueError("Expected 768 finite embedding values")

    now = datetime.now(timezone.utc).isoformat()

    with connect() as db:
        # Serialize competing writers before checking for duplicates.
        db.execute("BEGIN IMMEDIATE")

        row = db.execute("""
            SELECT id FROM knowledge
            WHERE project = ? AND content = ?
            LIMIT 1
        """, (project, content)).fetchone()

        if row:
            record_id = row[0]
        else:
            record_id = str(uuid.uuid4())

            db.execute("""
                INSERT INTO knowledge (
                    id, project, content,
                    source_type, source, status,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record_id,
                project,
                content,
                source_type,
                source,
                status,
                now,
                now
            ))

        # Insert an embedding only if one does not already exist.
        db.execute("""
            INSERT OR IGNORE INTO embeddings (
                knowledge_id, model, dimensions, vector
            )
            VALUES (?, ?, ?, ?)
        """, (
            record_id,
            model,
            768,
            vec.tobytes()
        ))

    return record_id
