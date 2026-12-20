# Luminesce: Fast but Reliable Install Guide

**Scope:** Pop!_OS / Linux, FastAPI Web UI. This replaces an older guide that mixed the Textual TUI, Piper, MCP, and RAG into the basic install.

**Status:** A practical checklist assembled from the existing Luminesce setup. Commands marked **VERIFY** still need to be tested on a clean target machine before this is called a reproducible installation guide. Preserve successful results in `install_impatient.notes`.

## 1. Check the host

```bash
python3 --version
command -v python3
command -v ollama
```

Do not enforce the old hard-coded `3.10.x or 3.11.x` check. Confirm the Python version supported by the actual dependencies; our recent runtime shows a Python 3.12 bytecode cache.

## 2. Get the Luminesce repository

Use the **actual repository URL**, not the old `github.com/yourname/luminesce` placeholder. On a machine where it has already been cloned:

```bash
cd ~/Luminesce
pwd
ls lumin/ui/web/app.py lumin/ui/web/models/config.py lumin/config.json
```

The last command checks that the expected Web UI files exist.

## 3. Python environment and dependencies

For a clean checkout without a `venv` directory:

```bash
python3 -m venv venv
source venv/bin/activate
python --version
```

**VERIFY** `requirements.txt` against imports used by the current Web UI, STT, and ONNX/TTS implementation before using it as a complete dependency list:

```bash
python -m pip install -r requirements.txt
python -m pip check
```

If a dependency is missing, document the package and version actually needed rather than guessing.

## 4. Ollama connection

The shared configuration currently records:

```text
lumin/config.json -> ollama.url = http://192.168.1.196:11434
```

Check the configured server and installed models:

```bash
curl -fsS http://192.168.1.196:11434/api/tags
ollama list
```

`ollama list` inspects models on the host where the command runs; the API check tests `.196`. Those may be different hosts.

Do **not** automatically pull `mistral:7b`, `llama3`, or any other old example model. Select a model that fits this machine and update the actual configuration as needed. If Ollama was installed as a Linux service, check `systemctl status ollama` before starting a second `ollama serve` process.

## 5. Review the real config

The Web UI loader in `lumin/ui/web/models/config.py` resolves these paths:

- `lumin/config.json`
- `lumin/embed_memory.json`
- `lumin/prompts/`
- `lumin/ui/web/index.html`
- `lumin/ui/web/static/`

Check that the main JSON file parses:

```bash
python -m json.tool lumin/config.json > /dev/null && echo 'config JSON OK'
```

**Current state:** Ollama points to `.196`; RAG is **not yet running locally** and its configured URL points to `.205:8001/rag`. Do not enable or install an RAG service as part of the baseline Web UI setup. Legacy MCP/Windows/Piper values remain in the sample configuration but have not been proven to be consumed by the Web UI.

## 6. Voice assets

### Vosk STT

The configuration currently names:

```text
lumin/models/vosk/vosk-model-small-en-us-0.15
```

Inspect it and confirm the package is installed:

```bash
ls -ld lumin/models/vosk/vosk-model-small-en-us-0.15
python -c 'import vosk; print("Vosk import OK")'
```

**VERIFY:** model loading and recording through the actual browser workflow.

### Melo/VITS ONNX TTS

**Do not install Piper.** Current speech output uses the Melo/VITS ONNX implementation, whose runtime dependencies must be verified against source code.

A working-machine setup uses a root-level link:

```text
~/Luminesce/model.onnx -> lumin/models/onnx/model.onnx
```

Check before creating anything:

```bash
ls -l lumin/models/onnx/model.onnx model.onnx
```

Only when the target model exists and no `model.onnx` path already exists:

```bash
ln -s lumin/models/onnx/model.onnx model.onnx
```

**VERIFY:** browser TTS playback, model path behavior, and voice assets.

## 7. Run the Web UI

Use the startup command already recorded in the project documentation:

```bash
cd ~/Luminesce
source venv/bin/activate
uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
```

For a browser on the same machine, try `http://localhost:8000`. For a trusted LAN client, use `http://192.168.1.196:8000` **if** this application is actually running on `.196` and port `8000` is reachable.

Access restricted to trusted LAN clients is recommended when using HTTP.

## 8. Baseline smoke tests

1. Open the browser UI.
2. Select an installed Ollama model.
3. Send `hello` and confirm a response.
4. Test image upload with an available compatible vision model.
5. Test Vosk microphone input and Melo/VITS ONNX audio output independently.
6. Return to web-search integration after the baseline works. **RAG remains a later phase.**

For Windows/Edge microphone testing across LAN HTTP, see [`client_microphone_setup.md`](client_microphone_setup.md). The insecure-origin flag is a development workaround; prefer HTTPS for a permanent deployment.

## 9. Optional systemd service for the Web UI

**VERIFY the working manual launch first.** The following is a **template**, not a tested drop-in unit. Adapt the account, locations, permissions, and chosen port.

Save as `/etc/systemd/system/luminesce-web.service`:

```ini
[Unit]
Description=Luminesce FastAPI Web UI
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=sjm
WorkingDirectory=/home/sjm/Luminesce
ExecStart=/home/sjm/Luminesce/venv/bin/uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

After verifying the file paths and that the service user has access to the project:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now luminesce-web.service
systemctl status luminesce-web.service
journalctl -u luminesce-web.service -n 50 --no-pager
```

**Do not enable `luminesce-rag` or `luminesce-mcp` as part of this install.** Neither is currently a verified requirement for the Web UI.

## 10. Troubleshooting checklist

- **Ollama unavailable:** Confirm the configured URL, `/api/tags` response, service status and LAN binding.
- **Web UI won't start:** Read the traceback. Confirm the venv, dependencies, entry point and paths.
- **Microphone denied:** Check Windows permissions, Edge site permission and secure context.
- **TTS silent:** Verify the ONNX model file/link and the actual Melo/VITS implementation; do not troubleshoot Piper.
- **RAG unavailable:** Expected until local RAG deployment is intentionally completed.
- **Web search unavailable:** Continue integration/testing separately rather than blocking baseline chat.

## Documentation follow-up

- Compare all operational commands against a fresh installation and record passing results in `install_impatient.notes`.
- Link installation, configuration, client microphone, models, and voice notes from the root `README.md`.
- Keep legacy TUI/MCP knowledge for selective migration, not as required installation steps.

## External references

- [Ollama Linux installation](https://docs.ollama.com/linux)
- [Ollama CLI](https://docs.ollama.com/cli)
- [Python virtual environments](https://docs.python.org/3/library/venv.html)
- [systemd service units](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
