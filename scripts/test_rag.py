#!/usr/bin/env python3
"""Isolated SQLite + FAISS regression tests. Never touches production SSD."""
import sqlite3
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lumin.rag import database, vector_store


def main():
    with tempfile.TemporaryDirectory(prefix="luminesce-rag-test-") as temp:
        folder = Path(temp)
        db_path = folder / "test.db"
        old_connect = database.connect
        old_vector_connect = vector_store.connect
        old_storage = vector_store.STORAGE
        old_index_path = vector_store.INDEX_PATH
        old_index = vector_store._index
        old_ids = vector_store._record_ids
        old_check = vector_store.check_storage

        database.connect = lambda: sqlite3.connect(db_path, timeout=30)
        vector_store.connect = database.connect
        vector_store.STORAGE = folder
        vector_store.INDEX_PATH = folder / "test.index"
        vector_store.check_storage = lambda: None
        try:
            database.initialize()
            bob = database.add_knowledge("bob", "Pallet joints need reinforcement.", "test")
            dorthy = database.add_knowledge("dorthy", "Canvas seams need reinforcement.", "test")
            assert database.get_knowledge(bob, "bob") is not None
            assert database.get_knowledge(bob, "dorthy") is None
            assert database.get_knowledge(dorthy, "bob") is None
            print("PASS: SQLite persistence and project filtering")

            duplicate_id = database.add_knowledge("bob", "Pallet joints need reinforcement.", "test")
            assert duplicate_id == bob
            with database.connect() as db:
                count = db.execute(
                    "SELECT COUNT(*) FROM knowledge WHERE project=? AND content=?",
                    ("bob", "Pallet joints need reinforcement."),
                ).fetchone()[0]
            assert count == 1
            print("PASS: Duplicate knowledge prevented")

            # Synthetic vectors: deterministic and no Ollama dependency.
            a = np.zeros(768, dtype=np.float32)
            b = np.zeros(768, dtype=np.float32)
            a[0] = 1.0
            b[1] = 1.0
            database.save_embedding(bob, a)
            database.save_embedding(dorthy, b)
            assert np.array_equal(database.get_embedding(bob), a)
            assert np.array_equal(database.get_embedding(dorthy), b)
            print("PASS: SQLite embedding storage")

            assert vector_store.rebuild_index() == 2
            assert vector_store.INDEX_PATH.exists()
            import faiss
            restored = faiss.read_index(str(vector_store.INDEX_PATH))
            assert restored.ntotal == 2
            assert set(vector_store._record_ids) == {bob, dorthy}
            print("PASS: FAISS reconstruction and saved index")

            # Both rows must commit together; a duplicate must reuse its UUID.
            atomic_id = database.store_knowledge_with_embedding(
                project="bob", content="Atomic pallet test", vector=a,
                source_type="test",
            )
            assert database.get_knowledge(atomic_id, "bob") is not None
            assert np.array_equal(database.get_embedding(atomic_id), a)
            again = database.store_knowledge_with_embedding(
                project="bob", content="Atomic pallet test", vector=a,
                source_type="test",
            )
            assert again == atomic_id
            with database.connect() as db:
                count = db.execute(
                    "SELECT COUNT(*) FROM knowledge WHERE project=? AND content=?",
                    ("bob", "Atomic pallet test"),
                ).fetchone()[0]
            assert count == 1
            print("PASS: Atomic knowledge and embedding storage")

            # Force failure after knowledge INSERT, before embedding INSERT.
            with database.connect() as db:
                db.execute("""
                    CREATE TRIGGER fail_embedding
                    BEFORE INSERT ON embeddings
                    BEGIN
                        SELECT RAISE(ABORT, 'Simulated embedding failure');
                    END;
                """)
            try:
                database.store_knowledge_with_embedding(
                    project="bob", content="Rollback test knowledge",
                    vector=a, source_type="test",
                )
            except sqlite3.IntegrityError:
                pass
            else:
                raise AssertionError("Expected simulated embedding failure")
            with database.connect() as db:
                count = db.execute(
                    "SELECT COUNT(*) FROM knowledge WHERE content=?",
                    ("Rollback test knowledge",),
                ).fetchone()[0]
            assert count == 0, "Failed transaction left incomplete knowledge"
            print("PASS: Failed ingestion rolled back completely")
            
            # Test recovery from a simulated FAISS write failure.
            with database.connect() as db:
                db.execute("DROP TRIGGER fail_embedding")

            recovery_id = database.store_knowledge_with_embedding(
                project="bob",
                content="Recoverable FAISS failure test",
                vector=b,
                source_type="test",
            )

            previous_index = vector_store._index
            previous_ids = list(vector_store._record_ids)
            previous_bytes = vector_store.INDEX_PATH.read_bytes()

            original_write = faiss.write_index

            def fail_write(*args, **kwargs):
                raise OSError("Simulated FAISS write failure")

            faiss.write_index = fail_write

            try:
                try:
                    vector_store.rebuild_index()
                except OSError as exc:
                    assert "Simulated FAISS write failure" in str(exc)
                else:
                    raise AssertionError("Expected FAISS failure")
            finally:
                faiss.write_index = original_write

            # SQLite must retain the committed knowledge.
            assert database.get_knowledge(recovery_id, "bob")
            assert np.array_equal(
                database.get_embedding(recovery_id), b
            )

            # Failed rebuild must preserve the previous index.
            assert vector_store._index is previous_index
            assert vector_store._record_ids == previous_ids
            assert vector_store.INDEX_PATH.read_bytes() == previous_bytes

            # Retry reconstruction from SQLite.
            assert vector_store.rebuild_index() == 4
            assert recovery_id in vector_store._record_ids

            print("PASS: FAISS failure recovery")
            
        finally:
            database.connect = old_connect
            vector_store.connect = old_vector_connect
            vector_store.STORAGE = old_storage
            vector_store.INDEX_PATH = old_index_path
            vector_store.check_storage = old_check
            vector_store._index = old_index
            vector_store._record_ids = old_ids


if __name__ == "__main__":
    main()
