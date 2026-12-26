# Luminesce RAG Installation (Linux / Pop!_OS)

**Status:** Tested RAG storage and setup validation on Pop!_OS host `192.168.1.196` in December 2026. This is a reproducible procedure for the current prototype, **not** a complete unattended fresh-machine installer. The separate RAG API service and Web UI integration are not yet verified on this host.

## Architecture

- Ollama at `127.0.0.1:11434` with `nomic-embed-text` (768-dimensional vectors)
- SQLite: `/mnt/luminesce-knowledge/metadata/knowledge.db` (authoritative knowledge and embeddings)
- FAISS: `/mnt/luminesce-knowledge/faiss/knowledge.index` (rebuildable similarity index)
- Python package: `lumin/rag/`
- Installer/validator: `scripts/setup_rag.sh`
- Target platform: Linux/Pop!_OS, **not Windows**. Windows may be used as a source-editing workstation.

## 1. Prerequisites

1. A working `~/Luminesce` checkout with its `venv` and the tested `lumin/rag/{database,embeddings,vector_store,knowledge}.py` files.
2. Ollama installed and serving locally with `nomic-embed-text` pulled.
3. Python dependencies installed in the virtual environment: `faiss`, `numpy`, `requests` and those required by the rest of Luminesce.
4. A separately prepared and mounted knowledge SSD at `/mnt/luminesce-knowledge`.

Verify from the repository root:

```bash
source venv/bin/activate
python3 -c 'import sqlite3, faiss, numpy, requests; print(sqlite3.sqlite_version, faiss.__version__, numpy.__version__)'
findmnt /mnt/luminesce-knowledge
```

Tested versions: SQLite **3.45.1**, FAISS **1.16.1**, NumPy **2.5.5**. These are observed versions, not declared minimum requirements.

## 2. Storage preparation (manual, destructive)

**Do not copy disk commands blindly.** First verify the actual target disk using `lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS,MODEL`, `sudo fdisk -l /dev/sda`, and `sudo wipefs -n /dev/sda`. On the tested host, `/dev/sda` was an unused **Timetec 256 GB SATA SSD**, and the system disk was `/dev/nvme0n1`. These device names may differ on other machines.

Only after independent verification and a backup of anything important, the tested initial partition/format commands were:

```bash
sudo parted -s /dev/sda mklabel gpt
sudo parted -s /dev/sda mkpart primary ext4 1MiB 100%
sudo mkfs.ext4 -L LUMIN_KNOWLEDGE /dev/sda1
```

**These commands erase/recreate disk structures. Never include them in `setup_rag.sh`. Never rerun `mkfs` on an existing knowledge volume.**

The tested filesystem UUID was `11866d2c-bcbd-49a2-b865-67cf6497c92a`. Use `lsblk -f` to obtain the actual UUID on a new installation.

```bash
sudo mkdir -p /mnt/luminesce-knowledge
sudo mount UUID=11866d2c-bcbd-49a2-b865-67cf6497c92a /mnt/luminesce-knowledge
findmnt /mnt/luminesce-knowledge
```

Back up `/etc/fstab` before editing. The tested line was:

```fstab
UUID=11866d2c-bcbd-49a2-b865-67cf6497c92a /mnt/luminesce-knowledge ext4 defaults,nofail 0 2
```

Use the UUID for **your** disk, not necessarily this example. After editing:

```bash
sudo systemctl daemon-reload
sudo mount -a
findmnt /mnt/luminesce-knowledge
```

For the tested single-user deployment, the directories were created and owned by `sjm`:

```bash
sudo mkdir -p /mnt/luminesce-knowledge/{documents,faiss,metadata,backups}
sudo chown sjm:sjm /mnt/luminesce-knowledge /mnt/luminesce-knowledge/{documents,faiss,metadata,backups}
```

Use the actual service account for a customer deployment. Do not recursively change ownership of `lost+found`. A `backups/` directory on the same SSD does **not** protect against SSD failure; keep off-device backups.

## 3. Run the setup validator

From `~/Luminesce` on Linux:

```bash
bash -n scripts/setup_rag.sh
bash scripts/setup_rag.sh
```

The script checks Linux, non-root execution, the mounted/writable SSD, Python environment/dependencies, local Ollama, the Nomic embedding endpoint and its 768-dimensional output. It creates missing knowledge directories, initializes SQLite, and rebuilds FAISS from stored SQLite embeddings.

**It does not** install Ollama, create a virtual environment, format a disk, install systemd services, or run a complete multi-user security audit.

### Verified output on the test host

```text
[RAG] Storage mounted: /dev/sda1
[RAG] SQLite 3.45.1; FAISS 1.16.1; NumPy 2.5.5
[RAG] Checking local Ollama on 127.0.0.1:11434
[RAG] Nomic model present
[RAG] Nomic embedding check passed
[RAG] Database initialized; FAISS rebuilt from 6 stored embeddings
[RAG] PASS: RAG setup checks completed. No disk formatting or service changes performed.
```

The same output was observed on a second run, with **6** embeddings again. This verifies basic repeatability without duplicate ingestion during setup, not every possible failure mode.

## 4. Tested component behavior

- SQLite database initialized on the SSD; records survived a fresh Python process.
- Nomic returned a 768-dimensional embedding for a sample bolt-thread sentence.
- FAISS wrote and reloaded a real embedding; an exact-vector lookup returned distance `0.0`.
- SQLite stored an embedding BLOB linked to a knowledge UUID and recovered it in a separate process.
- FAISS was rebuilt from SQLite embeddings and mapped back to a knowledge record.
- A query for damaged bolt threads retrieved the expected record, with L2 distance about `0.1283`.
- `ingest_knowledge()` stored and indexed a worker test observation and `search_knowledge()` retrieved it.
- Bob and Dorthy project filtering returned their respective records, but this is **not yet an authorization test**.

### Known issues and limitations

- Repeated ingestion of identical content created duplicate records in `bob` and `dorthy`. Duplicate prevention and source-event preservation still need design and testing.
- The current `knowledge.py` workflow performs embedding, SQLite writes, and FAISS rebuild in separate steps. It is **not fully transactional**.
- FAISS rebuilding from SQLite is implemented; production concurrency, index consistency under simultaneous writes, and robust recovery still need testing.
- Project filtering does not substitute for authentication and authorization.
- Search results are not yet filtered by a calibrated relevance threshold.
- Existing legacy RAG endpoints may still reference the old `vector_store.py` functions; do not start the old server with the rewritten modules without updating its callers.
- A previously running legacy RAG server on `192.168.1.205:8001` is separate from the new local development on `192.168.1.196`.

## 5. Backup and recovery

SQLite is authoritative. For an online-consistent backup, use Python's SQLite backup API, rather than copying a live database file directly:

```python
import sqlite3
source = sqlite3.connect('/mnt/luminesce-knowledge/metadata/knowledge.db')
backup = sqlite3.connect('/mnt/luminesce-knowledge/backups/knowledge-test.db')
with backup:
    source.backup(backup)
backup.close()
source.close()
```

Store an additional backup **off the knowledge SSD**. To regenerate the FAISS index from existing SQLite embeddings (with a stopped writer/service), run:

```bash
venv/bin/python3 - <<'PY'
from lumin.rag.database import initialize
from lumin.rag.vector_store import rebuild_index
initialize()
print('Rebuilt vectors:', rebuild_index())
PY
```

## 6. Troubleshooting

- **SSD missing:** `findmnt /mnt/luminesce-knowledge`; confirm UUID and `/etc/fstab`. Do not write to an unmounted directory.
- **Permission denied:** check ownership and service account; avoid running the RAG service as root.
- **Ollama unavailable:** check the local service and `curl http://127.0.0.1:11434/api/tags`.
- **Nomic missing:** install/pull `nomic-embed-text` using your established Ollama setup, then rerun the validator.
- **FAISS count unexpected:** inspect SQLite's `embeddings` table and duplicate ingestion; the index is rebuilt from SQLite.
- **Old API errors:** verify callers have been migrated to the new `search_knowledge()` / `ingest_knowledge()` interfaces.

## 7. Next work

1. Fix duplicate ingestion and preserve source evidence.
2. Add transaction/recovery safeguards around knowledge writes and index rebuilds.
3. Implement automated, isolated regression tests (`scripts/test_rag.py`).
4. Integrate the new RAG service with the FastAPI Web UI.
5. Update root installation documentation to reference this guide, after validating the full setup.

**Development rule:** Inspect → Implement → Test → Document → Commit. No untested installation changes should be committed as working.
