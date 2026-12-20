"""DEPRECATED 2026-12-07 - superseded by llama_embed_proxy.py + llama-server.exe (llama.cpp GGUF).

Kept only as a rollback path. start-memory.ps1 no longer launches this file.
To roll back: stop 8890/8899, then run this script directly (needs torch +
sentence-transformers in the venv) and drop the llama.cpp backend.

Original purpose: OpenAI-compatible embeddings server: kai-studio EG2 (768d native) -> 512d MRL truncated + L2 renorm.

Reuses the exact EG2 weight files from the kai-studio backend (default path below; EG2_MODEL_PATH overrides it). No torch DLL issues:
sentence-transformers is used from the hindsight venv (torch fixed there).
"""
import os
import uvicorn
import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

def _resolve_model_path() -> str:
    env = os.environ.get("EG2_MODEL_PATH")
    if env:
        return env
    return r"D:\kaikaikid\tools\kai-studio\backend\assets\models\embeddinggemma-2"


MODEL_PATH = _resolve_model_path()
TARGET_DIM = int(os.environ.get("EG2_DIM", "512"))
QUERY_PREFIX = "task: search result | query: "
DOC_PREFIX = "title: "
DOC_INFIX = " | text: "

model = SentenceTransformer(MODEL_PATH)
app = FastAPI()


class EmbReq(BaseModel):
    model: str = "eg2-512"
    input: str | list[str]


def prefix(text: str, role: str) -> str:
    if text.startswith(QUERY_PREFIX) or text.startswith(DOC_PREFIX):
        return text
    if role == "query":
        return QUERY_PREFIX + text
    return DOC_PREFIX + "" + DOC_INFIX + text


def embed(texts: list[str], role: str) -> list[list[float]]:
    vecs = model.encode([prefix(t, role) for t in texts], convert_to_numpy=True, normalize_embeddings=True)
    arr = np.asarray(vecs, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    arr = arr[:, :TARGET_DIM]
    norms = np.linalg.norm(arr, axis=-1, keepdims=True)
    arr = arr / np.where(norms == 0, 1.0, norms)
    return [v.tolist() for v in arr]


@app.post("/v1/embeddings")
async def embeddings(req: EmbReq):
    texts = [req.input] if isinstance(req.input, str) else req.input
    vectors = embed(texts, "document")
    return {
        "object": "list",
        "model": req.model,
        "data": [{"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vectors)],
        "usage": {"prompt_tokens": 0, "total_tokens": 0},
    }


@app.get("/v1/models")
async def models():
    return {"object": "list", "data": [{"id": "eg2-512", "object": "model", "owned_by": "kai-studio"}]}


@app.get("/health")
async def health():
    return {"status": "ok", "dim": TARGET_DIM, "model": MODEL_PATH}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8890, log_level="info")
