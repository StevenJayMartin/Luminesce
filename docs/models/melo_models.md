# Melo/VITS ONNX Speech Model

**Current Luminesce speech output:** Melo/VITS ONNX, **not Piper**. This document records the model layout known from the working installation; runtime implementation details still need to be verified against the Web UI source.

## Expected model layout

```text
~/Luminesce/lumin/models/onnx/model.onnx
~/Luminesce/model.onnx -> lumin/models/onnx/model.onnx
```

The root-level symbolic link was required on the earlier working Luminesce machine.

## Verify files and link

From the project root:

```bash
cd ~/Luminesce
ls -l lumin/models/onnx/model.onnx model.onnx
readlink model.onnx
```

Only **if the model file exists** and `model.onnx` does not already exist, create the link:

```bash
ln -s lumin/models/onnx/model.onnx model.onnx
```

Do not overwrite an existing model or link without checking what it points to.

## Runtime requirements: verification pending

Before calling the installation reproducible, inspect the actual Melo/VITS ONNX code and record:

- Python or browser runtime and package dependencies.
- All required auxiliary model/configuration files, not just `model.onnx`.
- Exact model path and any relative path assumptions.
- Sample rate, voice configuration, and audio output pathway from the implementation.

No Piper executable, Piper voice download, or `en_US-ryan-*` model is required by this documented approach.

## Functional test

1. Launch the FastAPI Web UI with its working Python environment.
2. Send a basic message to produce text.
3. Trigger voice playback and verify audible output.
4. If it fails, inspect the Web UI server logs and browser errors, then check actual model paths and dependencies.

## Related documentation

- [`../getting_started.md`](../getting_started.md)
- [`../install_guide.md`](../install_guide.md)
- Voice implementation documentation in `docs/voice/` (audit pending).
