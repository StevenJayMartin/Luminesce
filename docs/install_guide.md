# Luminesce: Fast but Reliable Install Guide

**Scope:** Pop!_OS / Linux, FastAPI Web UI. The legacy Textual TUI, MCP, and Piper are not baseline Web UI installation requirements.

**Status (December 31, 2026):** Updated from the working Luminesce deployment. Commands marked **VERIFY** still require testing on a clean target machine. Record tested installation results in `install_impatient.notes`.

## 1. Check the host

```bash
python3 --version
command -v python3
command -v ollama
```

### Verified reference environment

The working Luminesce installation was tested with:

- OS: Pop!_OS 24.04 LTS
- Ubuntu base: Noble (24.04)
- Python: 3.12.3
- ONNX Runtime: 1.32.0
- Installation directory: `/home/sjm/Luminesce`
- LAN address: `192.168.1.196`

### Reference GPU configuration

The working Luminesce host uses:

- NVIDIA Tesla M60 (two GPU devices)
- 8 GB VRAM per device
- NVIDIA driver 580.178.04
- Driver-reported CUDA version 13.0

Verify GPU detection using:

(venv) sjm@pop-os:~/Luminesce$ nvidia-smi
Fri Jan  1 11:37:42 2027
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 580.178.04             Driver Version: 580.178.04     CUDA Version: 13.0     |
+-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  Tesla M60                      Off |   00000000:03:00.0 Off |                  Off |
| N/A   32C    P8             14W /  150W |       2MiB /   8192MiB |      0%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+
|   1  Tesla M60                      Off |   00000000:04:00.0 Off |                  Off |
| N/A   26C    P8             13W /  150W |       2MiB /   8192MiB |      0%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|  No running processes found                                                             |
+-----------------------------------------------------------------------------------------+

These values describe the reference installation.
Adapt usernames, paths, and network addresses for other machines.

Do not enforce an obsolete Python version check. Confirm compatibility with current dependencies; the recent runtime showed Python 3.12 bytecode caches.

## 2. Get the Luminesce repository

Use the actual repository URL, not a placeholder. On an already-cloned machine:

```bash
cd ~/Luminesce
pwd
ls lumin/ui/web/app.py lumin/ui/web/models/config.py lumin/config.json
```

## 3. Python environment and dependencies

For a clean checkout without `venv`:

```bash
python3 -m venv venv
source venv/bin/activate
python --version
python -m pip install -r requirements.txt
python -m pip check
```

**VERIFY:** Check `requirements.txt` against imports used by the current Web UI, Vosk STT, and ONNX TTS. Record missing packages and tested versions instead of guessing.

## 4. Ollama connection

An earlier configuration snapshot pointed `lumin/config.json` at `http://192.168.1.196:11434`. **Verify the current value rather than treating this as a fixed installation address.**

```bash
curl -fsS http://192.168.1.196:11434/api/tags
ollama list
```

`ollama list` inspects models on the host where it runs, which may differ from the configured Ollama server. Do not automatically pull an outdated example model. If Ollama is managed by systemd, check `systemctl status ollama` before attempting to launch another server.

## 5. Review the real configuration

The Web UI loader in `lumin/ui/web/models/config.py` resolves:

- `lumin/config.json`
- `lumin/embed_memory.json`
- `lumin/prompts/`
- `lumin/ui/web/index.html`
- `lumin/ui/web/static/`

Validate JSON:

```bash
python -m json.tool lumin/config.json > /dev/null && echo 'config JSON OK'
```

**Current state (December 31, 2026):** The RAG API is deployed locally on `127.0.0.1:8001`, managed by `lumin-rag.service`. SQLite stores authoritative knowledge on the mounted knowledge SSD, with FAISS providing semantic retrieval. Genesis CLI imports and read-only Genesis Web API operations have been tested. Genesis Web imports remain disabled, and Web Chat does not yet automatically retrieve persistent RAG knowledge. Verify the current Ollama URL and any old `.205` RAG configuration references before use. Legacy MCP/Windows/Piper values are not established Web UI requirements.

## 6. Voice assets

### Vosk STT

The configuration has named:

```text
lumin/models/vosk/vosk-model-small-en-us-0.15
```

```bash
ls -ld lumin/models/vosk/vosk-model-small-en-us-0.15
python -c 'import vosk; print("Vosk import OK")'
```

**VERIFY:** Browser microphone capture and transcription on the target machine.

### Melo/VITS ONNX TTS

**Do not install Piper.** Current speech output uses the Melo/VITS ONNX implementation. Check the model and root-level symbolic link:

```bash
ls -l lumin/models/onnx/model.onnx model.onnx
```

If the target exists and `model.onnx` does not already exist:

```bash
ln -s lumin/models/onnx/model.onnx model.onnx
```

Expected link: `~/Luminesce/model.onnx -> lumin/models/onnx/model.onnx`.

**VERIFY:** ONNX runtime dependencies, voice assets, and browser playback.

## 7. Run the Web UI

For manual testing when the systemd Web service is stopped:

```bash
cd ~/Luminesce
source venv/bin/activate
python3 -m uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` on the host. For a trusted LAN client, use the actual server IP, not an assumed `.196` address. Binding to `0.0.0.0` listens on all interfaces; restrict access with host and network firewall rules. **Do not expose the current Web UI to the public Internet or bridge it from the DMZ.**

## 8. Baseline smoke tests

1. Open the browser UI.
2. Select an installed Ollama model.
3. Send `hello` and confirm a response.
4. Test image upload using an available compatible vision model.
5. Test Vosk microphone input and Melo/VITS ONNX audio output separately.
6. Check RAG health: `curl -fsS http://127.0.0.1:8001/health`.
7. Check Genesis project discovery: `curl -fsS http://127.0.0.1:8000/api/genesis/projects`.
8. Check read-only preview: `curl -fsS http://127.0.0.1:8000/api/genesis/preview/bob` (when `genesis/bob.json` exists).

Persistent RAG ingestion and retrieval are working separately; **Web Chat-to-RAG prompt augmentation is not yet implemented**. Continue optional web-search testing independently of baseline chat.

For Windows/Edge microphone issues, see [`voice/client_microphone_setup.md`](voice/client_microphone_setup.md). Browser insecure-origin flags are development workarounds, not production security.

## 9. Web UI systemd service and Genesis administrator configuration

**Tested on Pop!_OS, December 31, 2026.** The actual service is `lumin-web.service`, not `luminesce-web.service`.

Service file: `/etc/systemd/system/lumin-web.service`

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

[Install]
WantedBy=multi-user.target
```

Adapt the username, paths, and network restrictions for each host. After creating the unit:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now lumin-web.service
systemctl status lumin-web.service --no-pager
sudo journalctl -u lumin-web.service -n 50 --no-pager
```

### Genesis administrator key

Create a protected directory and generate a new random key **on each installation**:

```bash
sudo install -d -m 700 /etc/luminesce
sudo bash -c 'umask 077; printf "LUMIN_GENESIS_ADMIN_KEY=%s\n" "$(openssl rand -hex 32)" > /etc/luminesce/web-admin.env'
sudo stat -c '%a %U:%G %n' /etc/luminesce/web-admin.env
```

Expected permissions: `600 root:root /etc/luminesce/web-admin.env`. Never commit or print the real key.

Create the service override:

```bash
sudo systemctl edit lumin-web.service
```

Add:

```ini
[Service]
EnvironmentFile=/etc/luminesce/web-admin.env
```

Activate and verify:

```bash
sudo systemctl daemon-reload
sudo systemctl restart lumin-web.service
systemctl status lumin-web.service --no-pager
```

**Verified authorization behavior:** Missing key configuration returned HTTP 503; missing request credentials returned HTTP 403; correct key and matching confirmation passed authorization but returned `"Import not yet enabled."` No Web API import was performed. See [`genesis_usage.md`](genesis_usage.md) for the complete tested workflow.

**Security:** The current Web UI uses HTTP. Send administrator credentials only over loopback for now; an API key is not a substitute for HTTPS. Do not forward ports or bridge the DMZ into Luminesce. LAN access also requires appropriate controls. The existing Web UI's other state-changing routes need a separate authorization review.

## 10. RAG service and troubleshooting

The current RAG service is `lumin-rag.service` and uses the local API on port 8001. Do not launch a second Uvicorn process on the same port.

```bash
systemctl status lumin-rag.service --no-pager
curl -fsS http://127.0.0.1:8001/health
```

For full RAG installation and storage prerequisites, use [`rag_install.md`](rag_install.md). The database checks that `/mnt/luminesce-knowledge` is mounted before connecting. Do not silently substitute the OS disk.

- **Ollama unavailable:** Confirm the configured URL, `/api/tags`, service status, and network binding.
- **Web UI won't start:** Check journal output, venv, dependencies, entry point, and model paths.
- **Microphone denied:** Check Windows/Edge permissions and secure-context requirements.
- **TTS silent:** Verify the ONNX model and symlink, not Piper.
- **RAG unavailable:** Check `lumin-rag.service`, port 8001, and knowledge SSD mount.
- **Genesis import 503:** Administrator key environment is not configured.
- **Genesis import 403:** Administrator key was not supplied or did not match.
- **Genesis import accepted but not stored:** Expected until the Web import implementation is enabled.
- **Web search unavailable:** Continue integration/testing separately from baseline chat.

## Documentation follow-up

- Test a fresh installation and record verified commands in `install_impatient.notes`.
- Link installation, configuration, RAG, Genesis, microphone, models, and voice documentation from root `README.md`.
- Keep legacy TUI/MCP knowledge for selective migration, not as installation prerequisites.
- Review and remove empty duplicate documentation placeholders only after checking inbound links.

## External references

- [Ollama Linux installation](https://docs.ollama.com/linux)
- [Ollama CLI](https://docs.ollama.com/cli)
- [Python virtual environments](https://docs.python.org/3/library/venv.html)
- [systemd service units](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
