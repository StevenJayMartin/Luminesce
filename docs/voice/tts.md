# Text-to-Speech (TTS)

Luminesce uses **Melo/VITS ONNX** for local,
offline text-to-speech synthesis.

The Web UI uses the project's ONNX TTS implementation,
not Piper.

## Components

- MeloTTS/VITS speech model
- ONNX model files
- sherpa-onnx runtime

## Model Location

The speech model assets are stored in:

```text
lumin/models/onnx/
```

Expected files:

- model.onnx
- tokens.txt
- lexicon.txt
- metadata.json

## Model Compatibility

The existing TTS implementation expects a compatible
Melo/VITS ONNX model.

Not every ONNX speech model is interchangeable.

## Symbolic Link

The tested Linux installation uses:

```bash
ln -s lumin/models/onnx/model.onnx model.onnx
```

This creates:

```text
~/Luminesce/model.onnx
```

## Installation

See [Melo Models](../models/melo_models.md)
for model installation and configuration.

See [Installation Guide](../install_guide.md)
for the complete Web UI setup.

## Legacy Piper Support

Piper is not the active TTS implementation.

Do not install Piper or download Piper voices
for the current Luminesce Web UI.