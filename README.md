<!-- LUMINESCE BANNER LOGO -->
![Luminesce banner](banner.svg)

### Lumin Assistant — Web UI

The Lumin Web UI provides a lightweight chat interface with model selection,
personality switching, file uploads, and agent reasoning display.

# 🌌 Luminesce  
### *Enlightenment without heat — a fully local, multi‑modal AI assistant platform*

**Screenshot: ui mcp tui**

![Lumin UI](./assets/lumin-tui-ui.png)

**Screenshot: ui web**

![Lumin UI](./assets/lumin-web-ui.png)

Luminesce is a **local‑first AI assistant platform** that blends voice, text, tools, RAG, MCP, and expressive UI into a single cohesive system.  
It’s designed for developers who want a *real* assistant architecture — not a toy demo, not a single‑file script, but a modular, extensible, multi‑modal AI stack.

Everything runs locally:  
**LLM, STT, TTS, RAG, Tools, TUI, Web UI, FastAPI, MCP.**  
No cloud. No telemetry. No hidden magic.

Just your machine. Your models. Your rules.

---

## 🌟 Philosophy: Enlightenment Without Heat

# Luminesce

Luminesce is a fully local AI assistant...
 
## Features

- **Local LLM** via Ollama  
- **RAG engine** for ingesting and querying documents  
- **MCP subsystem** for executing external tools via JSON‑RPC  
- **Voice input** using Vosk  
- **Voice output** using Piper  
- **Textual TUI** for terminal interaction  
- **Web UI** for browser interaction  
- **Unified tool registry** for local, RAG, and MCP tools  
- **Configurable personality, models, and tools**  

Luminesce is designed to be a self‑hosted personal assistant that runs entirely on your machine with no cloud dependencies.

## Quickstart

# Luminesce: impatient install and verification README

> Reproduced on Pop!_OS / Python 3.12, dual Tesla M60 host `192.168.1.196`, December 19, 2026.  
> **Scope:** FastAPI **Web UI**. The old Textual TUI, Piper settings, and MCP Windows paths are not part of this deployment.
>
> Commands assume user `sjm` and checkout `/home/sjm/Luminesce`. Adjust both for another machine. Run each section in order. The tested model and web service worked on the M60 host; microphone/record-button operation and every optional integration remain separate verification tasks.

## 0. Prerequisites and checkout

```bash
# Install Ollama on Linux (review remote install scripts before running)
curl -fsSL https://ollama.com/install.sh | sh

sudo apt update
sudo apt install -y python3.12-venv unzip curl wget

git clone https://github.com/StevenJayMartin/Luminesce.git
cd Luminesce
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

The install exercise found `ollama==0.6.5` missing from `requirements.txt`; to reproduce that tested environment:

```bash
python -m pip install 'ollama==0.6.5'
python -m pip show ollama vosk onnxruntime numpy uvicorn fastapi
```

**Repository maintenance:** add the Python Ollama client to `requirements.txt` and audit the rest against imports before publishing. `ollama` the CLI/service and `ollama` the Python package are distinct dependencies.

## 1. Vosk offline speech recognition model

The repository need not contain model weights. Download the owner's chosen model into its configured location:

```bash
cd ~/Luminesce
mkdir -p lumin/models/vosk
cd lumin/models/vosk
curl -fL --retry 3 -o vosk-model-small-en-us-0.15.zip \
  https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip -q vosk-model-small-en-us-0.15.zip
rm vosk-model-small-en-us-0.15.zip
cd ~/Luminesce

# Package and extracted model are separate checks
python -c 'import vosk; print("Vosk import OK")'
python -c 'from vosk import Model; Model("lumin/models/vosk/vosk-model-small-en-us-0.15"); print("Vosk model OK")'
```

In `lumin/config.json`, under `voice`, use this portable Linux path:

```json
"vosk_model_path": "lumin/models/vosk/vosk-model-small-en-us-0.15"
```

**Required Web UI source fix** if your checkout still hardcodes the old directory in `lumin/ui/web/app.py`: replace

```python
stt = SpeechToText(
    "lumin/models/vosk-model-small-en-us-0.15"
)
```

with

```python
stt = SpeechToText(
    config["voice"]["vosk_model_path"]
)
```

The `WorkingDirectory` in the systemd unit below makes that relative model path resolve from the repo root. Keep JSON syntax valid after editing.

## 2. Melo/VITS ONNX text-to-speech model

**The Web UI currently uses `lumin/voice/tts_onnx.py`, not the Piper instructions in the old `docs/voice/tts.md`.** Its constructor reads `model.onnx`, `tokens.txt`, and `lexicon.txt` from `lumin/models/onnx/`.

```bash
cd ~/Luminesce
mkdir -p lumin/models/onnx
cd lumin/models/onnx
BASE='https://huggingface.co/MiaoMint/MeloTTS-ONNX/resolve/main/onnx_exports/en_v2'
for file in model.onnx tokens.txt lexicon.txt metadata.json; do
  curl -fL --retry 3 "$BASE/$file" -o "$file" || exit 1
done
cd ~/Luminesce
ls -lh lumin/models/onnx/

# Compatibility link seen on the original working host; do not overwrite an existing file
if [ ! -e model.onnx ] && [ ! -L model.onnx ]; then
  ln -s lumin/models/onnx/model.onnx model.onnx
fi
ls -l model.onnx
```

Model source: https://huggingface.co/MiaoMint/MeloTTS-ONNX/tree/main/onnx_exports/en_v2

**Standalone TTS check** (the repository already includes `test_hello_long.py`):

```bash
cd ~/Luminesce
source venv/bin/activate
python3 test_hello_long.py
ls -lh hello.wav
# Optional on a machine with an audio output: aplay hello.wav
```

Known successful test: `hello world this is a speech synthesis test` resolved all eight words, wrote `hello.wav`, and reported **1.200 s** synthesis elapsed on the M60 system. The implementation only speaks words present in its model lexicon; this is not a guarantee of arbitrary-text coverage.

## 3. Configure backend for *this* host

Check `lumin/config.json` before starting the Web UI. The original checkout contained Windows paths, old Piper/TUI settings, and an Ollama URL for a different computer. For local Ollama, set at least:

```json
"ollama": {
  "url": "http://127.0.0.1:11434",
  "model": "llama3:latest",
  "mode": "generate",
  "embedding_model": "nomic-embed-text:latest"
}
```

This is a **fragment** to merge into the existing JSON; do not replace the whole config. Set model names to tags **actually installed on your host**. The observed working instance used `llama3:latest` and `nomic-embed-text:latest` on GPU, but the UI displayed `llama3:8b` as its active choice; check local tags rather than assuming they are aliases. Review RAG URL (`192.168.1.205:8001/rag` in the original config), personality mapping and UI default model. Optional RAG availability was **not** established by the shown installation logs.

Useful checks:

```bash
python3 -m json.tool lumin/config.json >/dev/null && echo 'config JSON valid'
ollama list
ollama ps
curl -fsS http://127.0.0.1:11434/api/version
```

If a model is missing, explicitly pull the desired exact tag, for example:

```bash
ollama pull llama3:latest
ollama pull nomic-embed-text:latest
```

## 4. systemd FastAPI Web UI

The working service definition was copied from the old crypto rack. For the `sjm` checkout, create:

```bash
sudo nano /etc/systemd/system/lumin-web.service
```

Paste the **unit contents**:

```ini
[Unit]
Description=Lumin Web UI
After=network.target

[Service]
Type=simple
User=sjm
WorkingDirectory=/home/sjm/Luminesce
ExecStart=/home/sjm/Luminesce/venv/bin/uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now lumin-web.service
systemctl status lumin-web.service --no-pager
journalctl -u lumin-web.service -n 40 --no-pager
```

The tested startup output contained **`Application startup complete`** and **`Uvicorn running on http://0.0.0.0:8000`** after the ONNX model, Vosk path, and Python Ollama package were fixed.

Open **http://192.168.1.196:8000** from the LAN (substitute your server IP). Avoid exposing port 8000 directly to the public internet without appropriate authentication and network controls.

## 5. Copy/paste smoke tests: curl and GPU

### Web service / local Ollama

```bash
# Use GET rather than HEAD, as root UI routes may not implement HEAD
curl -i http://127.0.0.1:8000/
curl -fsS http://127.0.0.1:11434/api/tags
curl -fsS http://127.0.0.1:11434/api/ps
```

### One-shot Ollama generation from this machine

```bash
curl -fsS http://127.0.0.1:11434/api/generate \
  -H 'Content-Type: application/json' \
  -d '{"model":"llama3:latest","prompt":"Explain quantum computing in 3 sentences.","stream":false}'
```

### Reusable Bash curl test (local or remote)

```bash
cat > /tmp/lumin-ollama-check.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail
HOST="${1:-http://127.0.0.1:11434}"
MODEL="${2:-llama3:latest}"
PROMPT="${3:-Tell me one interesting fact about rabbits.}"
# Python builds valid JSON even when the prompt contains quote characters.
PAYLOAD="$(MODEL="$MODEL" PROMPT="$PROMPT" python3 - <<'PY'
import json, os
print(json.dumps({'model': os.environ['MODEL'], 'prompt': os.environ['PROMPT'], 'stream': False}))
PY
)"
curl -fsS --max-time 300 "$HOST/api/generate" \
  -H 'Content-Type: application/json' -d "$PAYLOAD" \
  | python3 -c 'import json,sys; x=json.load(sys.stdin); print(x.get("response", x)); print("eval_count:",x.get("eval_count"),"eval_duration_ns:",x.get("eval_duration"))'
SH
chmod +x /tmp/lumin-ollama-check.sh

/tmp/lumin-ollama-check.sh http://127.0.0.1:11434 llama3:latest
# From an authorized host if the Ollama API is intentionally LAN-bound:
# /tmp/lumin-ollama-check.sh http://192.168.1.196:11434 llama3:latest
```

**Important:** `0.0.0.0:8000` is the FastAPI bind; it does **not** prove Ollama listens over the LAN on `:11434`. Use localhost on the M60 for the first Ollama test. Do not expose Ollama unintentionally.

### GPU observation during generation

```bash
ollama ps
nvidia-smi
watch -n 0.5 nvidia-smi
# In a second terminal, run a generation request while watching utilization.
```

Observed proof on the M60: `ollama ps` displayed **100% GPU** for `llama3:latest` and `nomic-embed-text:latest`; one `nvidia-smi` capture showed **44%** utilization and **3327 MiB** on GPU 0, **54%** and **3428 MiB** on GPU 1. A 0% snapshot while idle does not contradict resident VRAM or active compute at another moment.

## 6. Troubleshooting and maintenance

```bash
systemctl cat lumin-web.service
systemctl status lumin-web.service --no-pager
journalctl -u lumin-web.service -n 80 --no-pager
# Follow logs live; Ctrl+C exits the viewer, not the service
sudo journalctl -u lumin-web.service -f

# After configuration/code alterations:
sudo systemctl restart lumin-web.service

# If systemd has hit its failed-start limit:
sudo systemctl reset-failed lumin-web.service
sudo systemctl start lumin-web.service
```

- `NO_SUCHFILE lumin/models/onnx/model.onnx`: finish downloading the ONNX assets to the expected path.
- `Failed to create a model` from Vosk: check the extracted model directory and `config["voice"]["vosk_model_path"]`; make sure the Web UI actually reads that config field.
- `ModuleNotFoundError: ollama`: install the Python package in the **same venv used by systemd**, and update `requirements.txt`.
- Service says running but page is unreachable: test `curl -i http://127.0.0.1:8000/` at the server, then verify its LAN address/firewall.
- `:> file` truncates a file. **Do not carry the accidental truncation commands from shell history into instructions.**

## 7. Repository documentation cleanup (after verification)

- Update the root `README.md` to link here, plus `docs/install_guide.md`, `docs/voice/stt.md`, `docs/voice/tts.md`, and `docs/ui/web_ui.md`.
- Correct `docs/voice/stt.md` to describe the configured Vosk model path.
- Replace bogus Piper-specific Web UI TTS instructions with the actual Melo/VITS ONNX assets and test.
- Review/reconcile `lumin/models/README.md`, `lumin/docs/`, and obsolete directories before deleting anything.
- Prefer a configuration-driven Web UI; do **not** spend the installation guide documenting the old TUI.
- Run `python -m pip freeze > installed-working-versions.txt` for an audit snapshot, but do not blindly replace human-maintained requirements with the whole freeze without review.

## Sources

- Ollama generate API: https://docs.ollama.com/api/generate
- Vosk model catalog: https://alphacephei.com/vosk/models
- Melo/VITS ONNX model files: https://huggingface.co/MiaoMint/MeloTTS-ONNX/tree/main/onnx_exports/en_v2
- Tested run: user-supplied shell history and logs from the M60 deployment, December 19, 2026.
