#!/bin/bash

HOST="http://192.168.1.196:11434"
MODEL="${1:-llama3.2:3b}"
PROMPT="${2:-Explain quantum computing in one sentence.}"

echo "========================================"
echo "Ollama Remote LLM Test"
echo "Host:   $HOST"
echo "Model:  $MODEL"
echo "Prompt: $PROMPT"
echo "========================================"

curl -sS --fail-with-body "$HOST/api/generate" \
    -H "Content-Type: application/json" \
    -d "$(jq -n \
        --arg model "$MODEL" \
        --arg prompt "$PROMPT" \
        '{model:$model, prompt:$prompt, stream:false}')" \
    | jq -r '.response // .error'
