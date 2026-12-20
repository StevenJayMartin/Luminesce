# Ollama Models for Luminesce

The Luminesce FastAPI Web UI uses Ollama for language and vision interactions. Model availability is **host-specific**; do not treat old recommendation lists as required dependencies.

## Current configuration snapshot

From the shared `lumin/config.json`:

```json
"ollama": {
  "url": "http://192.168.1.196:11434",
  "model": "llama3:latest",
  "mode": "generate",
  "embedding_model": "nomic-embed-text:latest"
},
"reasoning": {
  "enabled": false,
  "model": "llama3:latest"
},
"vision": {
  "model": "mimo-v2.6"
}
```

These values are configuration entries only. In particular, they do **not** establish which models are installed or whether RAG/embeddings currently operate.

The configuration also contains `model_personality_map` entries such as `stable-code:3b`, `ornith-1.5:9b`, `mimo-v2.6:latest`, and `granite3.3:latest`. Confirm exact tags in Ollama before selecting them; `mimo-v2.6` and `mimo-v2.6:latest` are not written identically in the configuration.

## List available models

On the machine running Ollama:

```bash
ollama list
```

From a separate Luminesce host, inspect the configured remote server:

```bash
curl -fsS http://192.168.1.196:11434/api/tags
```

These commands may show **different hosts** if the Web UI and Ollama run on separate machines.

## Pull models only when needed

For a chosen model tag confirmed to be available, use:

```bash
ollama pull MODEL_TAG
```

Replace `MODEL_TAG` with an actual model name. Don't automatically download the old `llama3`, `mistral`, `phi3`, and `neural-chat` list. Choose according to the current Web UI behavior and host capacity.

## Basic API test

Example using the configured response model (requires it to be installed on `.196`):

```bash
curl -fsS http://192.168.1.196:11434/api/generate   -H 'Content-Type: application/json'   -d '{"model":"llama3:latest","prompt":"Say hello briefly.","stream":false}'
```

## To verify against code

- How model selection and installed-model discovery work in the Web UI.
- Whether `ollama.mode`, `embedding_model`, reasoning, and vision config fields are read.
- Which vision models succeed in the actual upload benchmark.
- RAG is **not yet running locally**; do not document embeddings as an active local retrieval service.
