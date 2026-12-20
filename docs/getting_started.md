# Getting Started with Luminesce

Luminesce is a local-AI assistant with a FastAPI browser interface and Ollama-backed models. Optional web search can retrieve external information; RAG is a separate feature and is **not yet running locally on the mid-server**.

This guide focuses on the **Web UI**, not the legacy Textual TUI.

## Prerequisites

- A Linux host with Python and a working virtual environment.
- Ollama installed and reachable from the Luminesce host.
- Project Python dependencies installed and checked against the current `requirements.txt`.
- Optional for speech input: the Vosk model at the configured path.
- Optional for speech output: the project's Melo/VITS ONNX runtime and model files (not Piper).

> The old documentation stated Python 3.10+. The precise minimum Python version has not yet been verified against current dependencies. The working development environment has used Python 3.12.

## Set Up the Repository

Use your actual Luminesce repository URL. The earlier `github.com/yourname/luminesce` URL was a placeholder, **not** a validated clone address.

If the repository already exists:

```bash
cd ~/Luminesce
source venv/bin/activate
```

Check the current dependency list before installation. If the repository's `requirements.txt` has been verified for this Web UI deployment, install it with:

```bash
python -m pip install -r requirements.txt
```

## Check Configuration

The Web UI configuration loader reads:

```text
lumin/config.json
```

Confirm the `ollama.url` points to the Ollama host you actually want. On the mid-server, the current example is:

```text
http://192.168.1.196:11434
```

The current `rag.url` still points to `192.168.1.205:8001/rag`; **do not assume local RAG is operational**. Avoid changing working values until their use has been verified in code.

See [`configuration.md`](configuration.md) for the configuration audit.

## Start the Web UI

The startup command recorded in our current deployment notes is:

```bash
cd ~/Luminesce
source venv/bin/activate
uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
```

Open the interface from a client on your trusted LAN:

```text
http://192.168.1.196:8000
```

This address assumes that Luminesce is running on `192.168.1.196`, listening on port `8000`, and that the firewall permits access. Check the live service before treating this URL as final.

## First-use Checks

1. Open the browser UI.
2. Confirm the expected Ollama models appear and select one that is installed.
3. Send a basic chat message and confirm a response.
4. If using images, select a compatible vision model and test an upload.
5. If using speech, test the browser microphone permission and Vosk input, then Melo/VITS ONNX playback.
6. Test web search separately when continuing that integration. **RAG is not a prerequisite for basic chat.**

For Windows clients using Microsoft Edge over LAN HTTP, see [`client_microphone_setup.md`](client_microphone_setup.md) for the temporary development workaround. HTTPS is preferred for long-term deployments.

## Speech Model Link

The previously working ONNX layout uses:

```text
~/Luminesce/model.onnx -> lumin/models/onnx/model.onnx
```

First inspect the target and any existing link:

```bash
ls -l lumin/models/onnx/model.onnx model.onnx
```

If `model.onnx` does not already exist and the target model exists, create the link from the repository root:

```bash
ln -s lumin/models/onnx/model.onnx model.onnx
```

## Not Part of the Current Getting-started Flow

- Piper voice installation
- Textual TUI startup
- `list tools`, `ingest <URL>`, and `mcp_time` legacy example commands
- An `always` voice mode expressed as YAML (the existing runtime uses JSON and the current Web UI behavior must be checked)

The old TUI may still contain useful integrations to evaluate later, but it is not the primary installation target.

## More Detail

See [`install_guide.md`](install_guide.md) and the tested installation notes (`install_impatient.notes`, location to be confirmed) for deeper deployment work. Check any instructions against the current repository before executing them.
