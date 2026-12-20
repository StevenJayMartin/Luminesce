# Vosk Speech-to-Text Model

Luminesce uses Vosk for speech recognition in its Web UI workflow.

## Configured model

Current `lumin/config.json` contains:

```json
"voice": {
  "vosk_model_path": "lumin/models/vosk/vosk-model-small-en-us-0.15",
  "listen_mode": "push_to_talk"
}
```

This is a **path reference**, not proof that the model is installed or loaded by every Web UI path.

## Check the installation

From `~/Luminesce` with the virtual environment active:

```bash
ls -ld lumin/models/vosk/vosk-model-small-en-us-0.15
python -c 'from vosk import Model; print("Vosk package OK")'
```

To verify model loading:

```bash
python - <<'PY'
from vosk import Model
Model('lumin/models/vosk/vosk-model-small-en-us-0.15')
print('Vosk model loaded')
PY
```

## Browser test

Open the FastAPI Web UI, grant microphone permission, use the speech input control, and check whether speech is transcribed. Windows Edge clients on LAN HTTP may require the development-only setup in [`../client_microphone_setup.md`](../client_microphone_setup.md).

## To verify against code

- Confirm how the Web UI resolves and loads `voice.vosk_model_path`.
- Confirm whether microphone device, silence thresholds, or wake-word settings in JSON are used in the browser workflow.
- Record any actual package/version constraints in installation notes.
