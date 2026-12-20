# Configuration (FastAPI Web UI)

This page covers **Luminesce Web UI** configuration, not the legacy Textual TUI. Some configuration keys and defaults have yet to be verified against the current source code; do not copy the old `lumin/config.json` example into a new installation.

## Start the Web UI

From the Luminesce repository root with the Python environment activated:

```bash
uvicorn lumin.ui.web.app:app --host 0.0.0.0 --port 8000
```

This is the startup command recorded in the previous documentation. **Verify that `lumin.ui.web.app:app` remains the current ASGI entry point before treating it as canonical.** Binding to `0.0.0.0` makes the service accessible on the local network; restrict access to trusted clients.

## What to Configure and Verify

| Area | Expected role | Source-code check needed |
| --- | --- | --- |
| Ollama | Local model API and selectable language/vision models | Current endpoint setting, model discovery, defaults |
| Web UI | FastAPI routes, browser chat and streaming | Actual entry point, host, port and WebSocket/HTTP transport |
| STT | Vosk speech recognition | Actual model location and loading mechanism |
| TTS | Melo/VITS ONNX speech synthesis | Current voice settings, model path and dependencies |
| RAG | Retrieval from ingested documents / FAISS | Separate-service URL or in-process access, enable switch |
| Semantic memory | Context for conversations | Actual storage and enable/disable settings |
| Web search | Optional retrieved search context | Actual toggle, implementation and configuration |
| Vision | Image-upload model workflow | Model selection and image processing settings |

**Do not assume** every row is configured in a single JSON file. Check the current Web UI modules and deployment environment for the actual source of each setting.

## Known Deployment Note: ONNX Model Link

The established working layout expects this symbolic link at the repository root:

```text
~/Luminesce/model.onnx -> lumin/models/onnx/model.onnx
```

Create it from the repository root if the target file exists:

```bash
cd ~/Luminesce
ln -s lumin/models/onnx/model.onnx model.onnx
```

Do not overwrite an existing file or symlink without checking it first (`ls -l model.onnx`).

## Client Microphone Permissions

Windows clients using Edge may need a secure-context workaround for testing a LAN HTTP origin. See [`client_microphone_setup.md`](client_microphone_setup.md). HTTPS is preferred for long-term use.

## Legacy Configuration: Do Not Reuse Unchecked

Previous documentation showed a mixture of YAML-like settings and `lumin/config.json` with Windows paths. That example mixed TUI and Web UI settings:

- `piper`, `piper.exe`, and `en_US-ryan-*`: obsolete for the current Melo/VITS ONNX implementation.
- `C:/HOME_Scripts/...`: machine-specific legacy Windows paths, not portable Linux deployment settings.
- `mcp.server_cmd`, `tools`, `ui.stream_to_terminal`, wake-word and terminal-UI settings: legacy or unverified in the current Web UI.
- `llama3`, `llama3.2`, and other sample model mappings: examples only, not a guaranteed installed-model list.
- `192.168.1.205`: old example host; verify the destination before configuring. The mid-server being built is `192.168.1.196`, but its Web UI and RAG ports must be confirmed independently.
- The old snippet contained HTML markup inside supposed JSON values and a YAML-looking example under a JSON heading, so neither was a trustworthy copy-and-paste configuration.

## Verify Configuration Against the Code

From the repository root, these read-only commands help locate real settings:

```bash
find lumin -type f \( -name '*.py' -o -name '*.json' -o -name '*.env' \) | sort
rg -n 'config\.json|os\.getenv|environ|BaseSettings|OLLAMA|VOSK|ONNX|FAISS|RAG|TTS' lumin
```

Review the matching Web UI files before adding a verified configuration example here. Keep the legacy TUI setup out of this primary installation guide.
