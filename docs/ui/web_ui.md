# Luminesce Web UI

**Status:** Active development
**Last verified:** December 31, 2026
**Platform:** FastAPI, WebSockets, Ollama, Pop!_OS

## Overview

Luminesce provides a browser-based interface for interacting
with locally hosted AI models.

The Web UI is the primary application interface.

The legacy Textual TUI is no longer the primary development target.

Luminesce follows a local-first architecture.

The Web UI is intended for trusted private-network use,
not public Internet exposure.

## Architecture

The main application is located at:

```text
lumin/ui/web/
```

Important components:

| File | Purpose |
|------|---------|
| app.py | FastAPI application and routes |
| core/ws_chat.py | WebSocket chat processing |
| core/semantic_memory.py | Existing semantic memory |
| routes/system.py | System API endpoints |
| routes/genesis.py | Genesis Web API |
| models/config.py | Configuration loading |
| models/state.py | Runtime model and personality state |
| static/ | Browser interface assets |

The application communicates with Ollama for AI inference.

The persistent RAG service is separate from the Web UI.

## Running the Web UI

From the Luminesce repository:

```bash
cd ~/Luminesce
source venv/bin/activate
```

Start manually:

```bash
python3 -m uvicorn lumin.ui.web.app:app \
  --host 0.0.0.0 \
  --port 8000
```

Port 8000 is used by the Web UI.

Binding to `0.0.0.0` makes the service listen on all
available network interfaces.

Firewall rules must restrict access to trusted networks.

Do not expose this service directly to the Internet.

## systemd Service

The tested Linux deployment uses:

```text
lumin-web.service
```

Inspect the service:

```bash
systemctl cat lumin-web.service
```

Check status:

```bash
systemctl status lumin-web.service --no-pager
```

Restart:

```bash
sudo systemctl restart lumin-web.service
```

The December 31 deployment uses:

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

Paths and usernames must be adjusted for other installations.

## Current Features

### Web Chat

The Web UI supports interactive chat through:

```text
/ws/chat
```

The WebSocket handler is implemented in:

```text
lumin/ui/web/core/ws_chat.py
```

The application supports streaming
