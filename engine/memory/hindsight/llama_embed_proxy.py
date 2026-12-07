"""OpenAI-compatible embeddings proxy: llama.cpp EmbeddingGemma-2 (768d) -> 512d MRL truncate + L2 renorm.

Replacement for eg2_embedding_server.py (torch + sentence-transformers, ~2.5 GB of deps).
Inference is delegated to llama-server.exe on 127.0.0.1:8899 (GGUF Q8_0, CUDA).
This process only reproduces the two things llama.cpp does NOT do for us:

  1. EG2 instruction prefixes
       document -> "title:  | text: " + text
       (a text already starting with QUERY_PREFIX or DOC_PREFIX is passed through verbatim,
        exactly like eg2_embedding_server.py did)
  2. MRL truncation 768 -> 512 dims + re-normalisation, so every 512-dim vector already
     stored in pg0 stays valid (measured cosine vs the old server: 0.999868).

Contract kept identical to the old server, so nothing upstream changes:
  POST /v1/embeddings   {"model": "...", "input": str | [str]}  -> OpenAI list of 512-dim vectors
  GET  /v1/models       -> [{"id": "eg2-512"}]
  GET  /health          -> {"status": "ok", "dim": 512, ...}

Env:
  LLAMA_EMBED_BACKEND   backend base URL          (default http://127.0.0.1:8899)
  LLAMA_EMBED_PORT      listen port              (default 8890)
  EG2_DIM               truncation target dim    (default 512)
"""
import json
import math
import os
import urllib.error
import urllib.request

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse

BACKEND = os.environ.get("LLAMA_EMBED_BACKEND", "http://127.0.0.1:8899").rstrip("/")
LISTEN_PORT = int(os.environ.get("LLAMA_EMBED_PORT", "8890"))
TARGET_DIM = int(os.environ.get("EG2_DIM", "512"))
BACKEND_MODEL = os.environ.get("LLAMA_EMBED_MODEL", "embeddinggemma-2-Q8_0.gguf")
SERVED_MODEL = "eg2-512"

QUERY_PREFIX = "task: search result | query: "
DOC_PREFIX = "title: "
DOC_INFIX = " | text: "

app = FastAPI()


def prefix(text: str) -> str:
    """Mirror eg2_embedding_server.prefix(text, 'document')."""
    if text.startswith(QUERY_PREFIX) or text.startswith(DOC_PREFIX):
        return text
    return DOC_PREFIX + "" + DOC_INFIX + text


def truncate_norm(vec: list[float]) -> list[float]:
    """MRL: keep the first TARGET_DIM components, then L2 renormalise."""
    v = vec[:TARGET_DIM]
    n = math.sqrt(sum(x * x for x in v))
    if n == 0.0:
        return v
    return [x / n for x in v]


def backend_embed(texts: list[str]) -> tuple[list[list[float]], dict]:
    payload = json.dumps({"model": BACKEND_MODEL, "input": texts}).encode("utf-8")
    req = urllib.request.Request(
        BACKEND + "/v1/embeddings",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    rows = sorted(body.get("data", []), key=lambda d: d.get("index", 0))
    return [r["embedding"] for r in rows], body.get("usage", {})


@app.post("/v1/embeddings")
async def embeddings(req: dict):
    raw = req.get("input", "")
    texts = [raw] if isinstance(raw, str) else list(raw)
    if not texts:
        return JSONResponse(
            status_code=400,
            content={"error": {"message": "input must be a non-empty string or array"}},
        )
    try:
        vectors, usage = backend_embed([prefix(t) for t in texts])
    except urllib.error.URLError as exc:
        return JSONResponse(
            status_code=503,
            content={"error": {"message": f"llama.cpp backend unreachable at {BACKEND}: {exc}"}},
        )
    if len(vectors) != len(texts):
        return JSONResponse(
            status_code=502,
            content={"error": {"message": f"backend returned {len(vectors)} vectors for {len(texts)} inputs"}},
        )
    return {
        "object": "list",
        "model": req.get("model", SERVED_MODEL),
        "data": [
            {"object": "embedding", "index": i, "embedding": truncate_norm(v)}
            for i, v in enumerate(vectors)
        ],
        "usage": usage or {"prompt_tokens": 0, "total_tokens": 0},
    }


@app.get("/v1/models")
async def models():
    return {"object": "list", "data": [{"id": SERVED_MODEL, "object": "model", "owned_by": "kai-mode"}]}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "dim": TARGET_DIM,
        "model": f"{BACKEND_MODEL} (via llama.cpp {BACKEND})",
        "backend": BACKEND,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=LISTEN_PORT, log_level="info")
