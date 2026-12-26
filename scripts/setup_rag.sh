#!/usr/bin/env bash
# Luminesce RAG: non-destructive Linux setup and health check.
# Run from any directory: bash scripts/setup_rag.sh
set -Eeuo pipefail

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
info() { printf '[RAG] %s\n' "$*"; }

[[ "$(uname -s)" == "Linux" ]] || fail "Linux only (Pop!_OS supported)."
[[ "${EUID}" -ne 0 ]] || fail "Run as the Luminesce user, not root."

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$REPO_ROOT"
[[ -f lumin/rag/database.py && -f lumin/rag/vector_store.py ]] || fail "Missing RAG modules in $REPO_ROOT"
[[ -x venv/bin/python3 ]] || fail "Missing venv/bin/python3; install Luminesce first."
PYTHON="$REPO_ROOT/venv/bin/python3"

STORAGE=/mnt/luminesce-knowledge
[[ -d "$STORAGE" ]] || fail "Missing $STORAGE; mount the SSD first."
mountpoint -q "$STORAGE" || fail "$STORAGE is not a mount point; refusing system-disk fallback."
[[ -w "$STORAGE" ]] || fail "$STORAGE is not writable by $(id -un)."
info "Storage mounted: $(findmnt -n -o SOURCE --target "$STORAGE")"

# Never partition, format, mount, install packages, or change systemd services here.
for directory in documents faiss metadata backups; do
    mkdir -p -- "$STORAGE/$directory" || fail "Cannot create $STORAGE/$directory"
done

"$PYTHON" - <<'PY'
import sqlite3
import numpy
import faiss
import requests
print(f"[RAG] SQLite {sqlite3.sqlite_version}; FAISS {faiss.__version__}; NumPy {numpy.__version__}")
PY

command -v curl >/dev/null || fail "curl is required."
info "Checking local Ollama on 127.0.0.1:11434"
curl --fail --silent --show-error --max-time 5 http://127.0.0.1:11434/api/tags \
    | "$PYTHON" -c 'import json,sys; data=json.load(sys.stdin); names=[m.get("name", "") for m in data.get("models", [])]; assert any(n.split(":")[0] == "nomic-embed-text" for n in names), "nomic-embed-text missing from Ollama"; print("[RAG] Nomic model present")' \
    || fail "Ollama unavailable or nomic-embed-text not installed."

# Explicitly validate the embedding endpoint, not just the model listing.
"$PYTHON" - <<'PY'
from lumin.rag.embeddings import embed_text
v = embed_text("Luminesce RAG installation check")
assert len(v) == 768, f"Expected 768 embedding dimensions, got {len(v)}"
print("[RAG] Nomic embedding check passed")
PY

# Idempotent schema initialization and index rebuild from authoritative SQLite.
"$PYTHON" - <<'PY'
from lumin.rag.database import initialize
from lumin.rag.vector_store import rebuild_index
initialize()
count = rebuild_index()
print(f"[RAG] Database initialized; FAISS rebuilt from {count} stored embeddings")
PY

info "PASS: RAG setup checks completed. No disk formatting or service changes performed."
