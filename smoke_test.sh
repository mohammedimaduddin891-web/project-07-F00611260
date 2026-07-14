#!/usr/bin/env bash
# smoke_test.sh — prove the box actually serves before you call it shipped.
# A model that "starts" is not a model that "answers." Test the seam.
#
#   ./smoke_test.sh            # tests http://localhost:8000
#   API=http://host:8000 ./smoke_test.sh
set -euo pipefail

API="${API:-http://localhost:8000}"
OLLAMA="${OLLAMA:-http://localhost:11434}"

echo "== 1. App liveness (/health) =="
code=$(curl -s -o /dev/null -w "%{http_code}" "$API/health")
[ "$code" = "200" ] || { echo "FAIL: /health returned $code"; exit 1; }
echo "ok ($code)"

echo "== 2. Backend reachable (Ollama /api/tags) =="
curl -fs "$OLLAMA/api/tags" >/dev/null || { echo "FAIL: backend unreachable"; exit 1; }
echo "ok"

echo "== 3. End-to-end inference (/explain) =="
body='{"reference":"Matthew 28:19","question":"What is the command given here?"}'
resp=$(curl -fs -X POST "$API/explain" -H "Content-Type: application/json" -d "$body")
echo "$resp" | grep -q '"answer"' || { echo "FAIL: no answer field"; echo "$resp"; exit 1; }
echo "ok — model answered"

echo
echo "ALL CHECKS PASSED. The box serves. Now read the answer — the model is"
echo "confident, fast, and sometimes wrong. You own the verdict, not it."
