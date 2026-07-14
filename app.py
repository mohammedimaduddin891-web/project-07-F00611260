"""app.py — a tiny FastAPI service that fronts a local LLM backend.

The point of this file is to prove the universal-API lesson of Chapter 7:
the same OpenAI-compatible call works whether the backend is Ollama, vLLM,
llama.cpp, SGLang, or NIM. Change one environment variable (OLLAMA_URL) and
nothing else moves.

Run locally:   uvicorn app:app --reload
Or in a box:   docker build -t verse-api:0.1 . && docker run -p 8000:8000 verse-api:0.1
"""
import os
import urllib.request
import json

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Verse Explainer", version="0.1")

# The backend base URL. In a container, point at host.docker.internal (Docker
# Desktop only) or the compose service name (http://ollama:11434). On a Linux host
# — the cloud/no-admin path — run with --network=host and http://localhost:11434.
# The /v1 suffix is the lingua franca.
BACKEND = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
MODEL = os.environ.get("MODEL", "llama3.2:3b")


class Ask(BaseModel):
    reference: str = Field(..., min_length=1, max_length=80)
    question: str = Field(..., min_length=1, max_length=500)


@app.get("/health")
def health():
    """Liveness probe target — the Dockerfile HEALTHCHECK hits this."""
    return {"status": "ok", "backend": BACKEND, "model": MODEL}


@app.post("/explain")
def explain(body: Ask):
    """Send the question to the local model via the OpenAI-compatible API."""
    payload = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You explain Bible passages plainly. Quote only the ESV."},
            {"role": "user", "content": f"{body.reference}: {body.question}"},
        ],
        "stream": False,
    }).encode()
    req = urllib.request.Request(
        f"{BACKEND}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer not-needed"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
    except Exception as exc:  # noqa: BLE001 — surface backend failures as 502
        raise HTTPException(status_code=502, detail=f"backend unreachable: {exc}")
    # The human still owns the verdict: this answer is unverified model output.
    return {"answer": data["choices"][0]["message"]["content"], "verified": False}
