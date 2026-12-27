#!/usr/bin/env python3
"""
Luminesce RAG Administration

Knowledge inspection and SQLite backups.
"""

import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lumin.rag.database import connect
from lumin.rag.vector_store import rebuild_index

BACKUP_DIR = Path("/mnt/luminesce-knowledge/backups")


def list_knowledge(project):
    """List stored knowledge for one project."""

    with connect() as db:
        rows = db.execute("""
            SELECT id, content, source_type,
                   source, status, created_at
            FROM knowledge
            WHERE project = ?
            ORDER BY created_at DESC
        """, (project,)).fetchall()

    print(f"\nProject: {project}")
    print(f"Records: {len(rows)}\n")

    for row in rows:
        record_id, content, source_type, source, status, created = row

        print(f"ID:      {record_id}")
        print(f"Content: {content}")
        print(f"Source:  {source_type} / {source}")
        print(f"Status:  {status}")
        print(f"Created: {created}")
        print("-" * 60)


def backup_database():
    """Create a consistent SQLite database backup."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_path = BACKUP_DIR / f"knowledge_{timestamp}.db"
    temporary_path = BACKUP_DIR / f".knowledge_{timestamp}.tmp"

    try:
        with connect() as source:
            with sqlite3.connect(temporary_path) as destination:
                source.backup(destination)

        with sqlite3.connect(temporary_path) as check:
            result = check.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if result != "ok":
                raise RuntimeError(
                    f"Backup integrity check failed: {result}"
                )

        temporary_path.replace(backup_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    print("Backup created successfully.")
    print(f"Location: {backup_path}")


def require_rag_stopped():
    """Refuse destructive operations while RAG is running."""

    result = subprocess.run(
        ["systemctl", "is-active", "--quiet", "lumin-rag.service"],
        check=False
    )

    if result.returncode == 0:
        raise RuntimeError(
            "RAG service is running. "
            "Stop lumin-rag.service before modifying knowledge."
        )

    if result.returncode != 3:
        raise RuntimeError(
            "Unable to confirm RAG service is stopped. "
            "Refusing destructive operation."
        )


def clear_project(project):
    """Safely delete all knowledge belonging to one project."""

    if not project or not project.strip():
        raise ValueError("Project name is required")

    # Never modify knowledge while the RAG service is running.
    require_rag_stopped()

    with connect() as db:
        count = db.execute("""
            SELECT COUNT(*)
            FROM knowledge
            WHERE project = ?
        """, (project,)).fetchone()[0]

    if count == 0:
        print(f"No knowledge found for project: {project}")
        return

    print(f"\nProject: {project}")
    print(f"Knowledge records to delete: {count}")
    print("WARNING: This operation permanently deletes knowledge.")

    confirmation = input(
        f"Type '{project}' to confirm deletion: "
    )

    if confirmation != project:
        print("Deletion cancelled.")
        return

    # Create a verified backup before deletion.
    backup_database()

    # Recheck service status immediately before modifying SQLite.
    require_rag_stopped()

    with connect() as db:
        db.execute("PRAGMA foreign_keys = ON")

        db.execute("""
            DELETE FROM knowledge
            WHERE project = ?
        """, (project,))

    # Rebuild FAISS from remaining SQLite embeddings.
    indexed = rebuild_index()

    print(f"\nProject '{project}' cleared successfully.")
    print(f"Remaining FAISS vectors: {indexed}")


def main():
    parser = argparse.ArgumentParser(
        description="Luminesce RAG Administration"
    )

    parser.add_argument(
        "command",
        choices=["list", "backup", "clear-project"]
    )

    parser.add_argument(
        "--project",
        help="Project identifier (required for list)"
    )

    args = parser.parse_args()

    if args.command == "list":
        if not args.project:
            parser.error("--project is required for list")

        list_knowledge(args.project)

    elif args.command == "backup":
        backup_database()
    
    elif args.command == "clear-project":
        if not args.project:
            parser.error("--project is required for clear-project")

        clear_project(args.project)

if __name__ == "__main__":
    main()