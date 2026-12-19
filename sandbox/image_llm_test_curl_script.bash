#!/usr/bin/env bash

# ============================================================
# Luminesce Vision Model Bake-Off
#
# Tests Ollama vision models against the same image.
# If no model is specified, automatically discovers
# vision-capable models using /api/show.
#
# Requirements:
#   curl
#   jq
#
# Usage:
#   ./curl_image_tester.bash
#   ./curl_image_tester.bash image.jpg
#   ./curl_image_tester.bash image.jpg qwen3-vl:8b
# ============================================================

set -euo pipefail

IMAGE="${1:-test.png}"
MODEL_ARG="${2:-}"

if [[ ! -f "$IMAGE" ]]; then
    echo "ERROR: Image not found: $IMAGE"
    exit 1
fi

PROMPT='Analyze this image.

Return:
1. Dominant colors
2. Pattern type
3. Suggested zipper color
4. Suggested thread color'

RESULTS_DIR="results"
mkdir -p "$RESULTS_DIR"

SUMMARY_FILE="${RESULTS_DIR}/summary.txt"
: > "$SUMMARY_FILE"

echo "Encoding image..."

B64_FILE="${RESULTS_DIR}/image.b64"
base64 -w0 "$IMAGE" > "$B64_FILE"

# ------------------------------------------------------------
# Model selection
# ------------------------------------------------------------

if [[ -n "$MODEL_ARG" ]]; then

    MODELS="$MODEL_ARG"

else

    echo
    echo "Discovering vision-capable models..."
    echo

    MODELS=""

    while read -r MODEL
    do
        [[ -z "$MODEL" ]] && continue

        if curl -s http://localhost:11434/api/show \
            -d "{\"name\":\"${MODEL}\"}" |
            jq -e '.capabilities | index("vision")' \
            >/dev/null 2>&1
        then
            MODELS+="${MODEL}"$'\n'
        fi

    done < <(ollama list | awk 'NR>1 {print $1}')

fi

if [[ -z "${MODELS//[$'\n\r\t ']}" ]]; then
    echo "No vision-capable models found."
    exit 1
fi

echo
echo "========================================"
echo "Luminesce Vision Model Bake-Off"
echo "========================================"
echo "Image: $IMAGE"
echo

echo "Models:"

while read -r MODEL
do
    [[ -z "$MODEL" ]] && continue
    echo "  $MODEL"
done <<< "$MODELS"

echo
echo "========================================"
echo

# ------------------------------------------------------------
# Testing loop
# ------------------------------------------------------------

while read -r MODEL
do
    [[ -z "$MODEL" ]] && continue

    SAFE_NAME=$(echo "$MODEL" | tr ':/' '__')

    PAYLOAD_FILE="${RESULTS_DIR}/${SAFE_NAME}_payload.json"
    RESPONSE_FILE="${RESULTS_DIR}/${SAFE_NAME}_response.json"

    echo "=================================="
    echo "$MODEL"
    echo "=================================="

    jq -n \
        --arg model "$MODEL" \
        --arg prompt "$PROMPT" \
        --rawfile img "$B64_FILE" \
        '{
            model: $model,
            stream: false,
            messages: [
                {
                    role: "user",
                    content: $prompt,
                    images: [$img]
                }
            ]
        }' > "$PAYLOAD_FILE"

    START=$(date +%s)

    HTTP_CODE=$(curl \
        -s \
        -o "$RESPONSE_FILE" \
        -w "%{http_code}" \
        -X POST \
        http://localhost:11434/api/chat \
        -H "Content-Type: application/json" \
        --data @"$PAYLOAD_FILE")

    END=$(date +%s)
    ELAPSED=$((END - START))

    echo "HTTP: $HTTP_CODE"
    echo "Time: ${ELAPSED}s"

    if [[ "$HTTP_CODE" == "200" ]]; then

        CONTENT=$(
            jq -r '.message.content // empty' \
            "$RESPONSE_FILE" 2>/dev/null || true
        )

        CHARS=$(printf "%s" "$CONTENT" | wc -c)

        echo "Chars: $CHARS"
        echo

        if [[ -n "$CONTENT" ]]; then
            echo "$CONTENT"
        else
            echo "NO CONTENT RETURNED"
        fi

        printf "%-30s | %4ss | %6s chars | PASS\n" \
            "$MODEL" \
            "$ELAPSED" \
            "$CHARS" \
            >> "$SUMMARY_FILE"

    else

        echo "FAILED"

        printf "%-30s | %4ss | HTTP %s | FAIL\n" \
            "$MODEL" \
            "$ELAPSED" \
            "$HTTP_CODE" \
            >> "$SUMMARY_FILE"

    fi

    echo
    echo

done <<< "$MODELS"

# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------

echo
echo "========================================"
echo "SUMMARY"
echo "========================================"

cat "$SUMMARY_FILE"

echo
echo "Artifacts saved in:"
echo "  $RESULTS_DIR/"
echo