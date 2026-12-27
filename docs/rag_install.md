# RAG Installation and Verification (Pop!_OS)

**Status:** Operational notes based on the tested Linux setup. Review paths and prerequisites before using on a fresh machine.

## Architecture

Luminesce RAG runs as a local FastAPI service with SQLite knowledge storage, Ollama `nomic-embed-text` embeddings (768 dimensions), and a FAISS `IndexFlatL2` index. SQLite is authoritative; FAISS can be rebuilt.

## Prerequisites

- Linux Pop!_OS host with the Luminesce repository at `/home/sjm/Luminesce` (adjust user/path for new installations).
- Python virtual environment with the project's dependencies, including FastAPI, Uvicorn, FAISS, NumPy, and the embedding client.
- Local Ollama available at `127.0.0.1:11434`, with `nomic-embed-text` pulled.
- Dedicated knowledge SSD mounted at `/mnt/luminesce-knowledge` with writable `metadata`, `faiss`, and `backups` directories.

**Important:** The tested disk has label `LUMIN_KNOWLEDGE` and UUID `11866d2c-bcbd-49a2-b865-67cf6497c92a`. Do **not** copy that UUID into another customer's `/etc/fstab`; discover the actual disk UUID first. Do not format a disk as part of routine setup.

## Setup

From the Linux checkout:

```bash
cd ~/Luminesce
source venv/bin/activate
bash scripts/setup_rag.sh
python3 scripts/test_rag.py
```

The setup script was previously validated for idempotent index reconstruction. Inspect its current implementation before running it on a different installation. The test script uses temporary test paths and previously passed persistence, duplicate, embedding, reconstruction, transaction, rollback, and index-recovery checks.

## systemd unit

Install on the **new host**, not the original legacy RAG host `192.168.1.205`:

```ini
# /etc/systemd/system/lumin-rag.service
[Unit]
Description=Luminesce RAG Server
After=network-online.target ollama.service
Wants=network-online.target

[Service]
Type=simple
User=sjm
WorkingDirectory=/home/sjm/Luminesce
Environment="PYTHONUNBUFFERED=1"
ExecStart=/home/sjm/Luminesce/venv/bin/python3 -m uvicorn lumin.rag.server:app --host 127.0.0.1 --port 8001
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Adjust `User`, `WorkingDirectory`, and `ExecStart` for the target machine. After saving the unit:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now lumin-rag.service
systemctl is-enabled lumin-rag.service
systemctl is-active lumin-rag.service
curl -s http://127.0.0.1:8001/health
```

Expected: `enabled`, `active`, and `{"status":"ok","service":"luminesce-rag"}`. The tested service on `192.168.1.196` ran successfully as `sjm` on port 8001. Binding to localhost avoids exposing the unauthenticated API to the LAN.

## Verify retrieval

```bash
curl -s -X POST http://127.0.0.1:8001/search \
  -H 'Content-Type: application/json' \
  -d '{"project":"bob","query":"pallet materials"}'
```

A fresh installation with no Bob knowledge may legitimately return an empty list. To seed a demo project, follow [Genesis Usage](genesis_usage.md).

## Operations and troubleshooting

```bash
journalctl -u lumin-rag.service -n 50 --no-pager
ss -ltnp '( sport = :8001 )'
findmnt /mnt/luminesce-knowledge
```

If the mount is absent, fix mounting before starting RAG. If Ollama or `nomic-embed-text` is unavailable, ingestion/search embeddings can fail. Do not manually delete SQLite or FAISS files to resolve a startup issue. Back up first; see [RAG Administration](rag_admin.md).

## Deployment notes

The Web UI and RAG are intended to run locally for each customer. The older RAG installation at `192.168.1.205` was intentionally left untouched during testing on `192.168.1.196`. The legacy Textual TUI is not part of this deployment guide. For the broader Luminesce installation, retain the required `~/Luminesce/model.onnx` symlink to `lumin/models/onnx/model.onnx` when documenting the actual Melo/VITS ONNX speech setup; do not describe Piper as the active TTS engine.
