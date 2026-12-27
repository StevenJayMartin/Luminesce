# RAG Administration

**Status:** Mixed: tested commands and proposed maintenance operations. Do not assume all listed features are production-ready.

## Runtime and storage

- Linux runtime: Pop!_OS test host `192.168.1.196`.
- Authoritative database: `/mnt/luminesce-knowledge/metadata/knowledge.db`.
- Index: `/mnt/luminesce-knowledge/faiss/knowledge.index`.
- Backup directory: `/mnt/luminesce-knowledge/backups`.
- Service: `lumin-rag.service`, bound to `127.0.0.1:8001`.

The dedicated knowledge SSD must be mounted. The admin script reuses `lumin.rag.database.connect()` which checks the mount.

## Tested: list knowledge

```bash
cd ~/Luminesce
source venv/bin/activate
python3 scripts/rag_admin.py list --project bob
```

Displays ID, content, source, status and creation time without modifying data.

## Tested: consistent SQLite backup

```bash
python3 scripts/rag_admin.py backup
```

The script uses `sqlite3.Connection.backup()` into a temporary file, runs `PRAGMA integrity_check`, then renames the verified file to a timestamped `.db` under `backups/`. On December 27, the test backup contained 10 knowledge records and 8 embeddings. Two test-project records lacked embeddings; this is not a backup failure.

### Inspect a backup read-only

Replace the filename with the actual backup reported by the command:

```bash
python3 - <<'PY'
import sqlite3
from pathlib import Path
p = Path('/mnt/luminesce-knowledge/backups/knowledge_20261227_134233_104685.db')
with sqlite3.connect(f'file:{p}?mode=ro', uri=True) as db:
    print('Integrity:', db.execute('PRAGMA integrity_check').fetchone()[0])
    print('Knowledge:', db.execute('SELECT COUNT(*) FROM knowledge').fetchone()[0])
    print('Embeddings:', db.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0])
PY
```

### Tested: temporary restore

```bash
python3 - <<'PY'
import sqlite3, tempfile
from pathlib import Path
backup = Path('/mnt/luminesce-knowledge/backups/knowledge_20261227_134233_104685.db')
with tempfile.TemporaryDirectory() as directory:
    restored = Path(directory) / 'restored.db'
    with sqlite3.connect(f'file:{backup}?mode=ro', uri=True) as source:
        with sqlite3.connect(restored) as target:
            source.backup(target)
    with sqlite3.connect(restored) as db:
        integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
        knowledge = db.execute('SELECT COUNT(*) FROM knowledge').fetchone()[0]
        embeddings = db.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0]
    print(integrity, knowledge, embeddings)
    assert integrity == 'ok'
PY
```

This verifies restoration to a disposable database. **It is not a tested procedure for replacing the live database.**

## Deletion and reset: NOT ready for routine use

- Individual-record and project deletion were tested on temporary SQLite copies with foreign keys enabled.
- A `require_rag_stopped()` guard was tested: it blocks `clear-project` when the systemd service is active.
- The full `clear-project` workflow, including FAISS synchronization and failure recovery, has **not** been tested end to end.
- Full reset and live restore are not implemented as validated administrative procedures.

**Do not run live `clear-project` or reset commands on valuable data yet.** Stop or coordinate all writers before any future offline maintenance; a systemd check alone does not lock SQLite. FAISS rebuilding from another process does not refresh the running server's in-memory index. After maintenance, restart the service and verify project-filtered searches. Keep verified backups and test failure recovery first.

## Service checks

```bash
systemctl status lumin-rag.service
curl -s http://127.0.0.1:8001/health
journalctl -u lumin-rag.service -n 50 --no-pager
```
