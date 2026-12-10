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

Multimodal input (single unified port; every modality lands in the same 512-dim space):
  input may be a string, a content object {"content": [part, ...]}, or an array
  mixing both. Supported part types, matching what llama.cpp embeddinggemma-2
  accepts on the backend through its mmproj (vision gemma4v + audio gemma4a):

    {"type": "text",        "text": "..."}
    {"type": "image_url",   "image_url": {"url": "data:image/png;base64,..." | "http(s)://..."}}
    {"type": "input_audio", "input_audio": {"data": "<base64>", "format": "wav"} | {"url": "..."}}
    {"type": "video_url",   "video_url": {"url": "..."}}   # forwarded, see note

  Notes that cost real debugging time:
    * the audio key MUST be "input_audio"; llama.cpp answers 400
      "unsupported content[].type" for "audio_url" or "audio".
    * the EG2 instruction prefix is applied to text parts only. Media vectors are
      forwarded untouched, otherwise "title:  | text: " would pollute them.
    * a pure-text batch is still sent to the backend as a plain list[str], so the
      512-dim vectors already stored stay bit-for-bit identical (verified by md5).
    * "video_url" is forwarded but NOT guaranteed: the mmproj carries no video
      encoder, llama.cpp can only try to sample frames through the vision tower.

Env:
  LLAMA_EMBED_BACKEND   backend base URL          (default http://127.0.0.1:8899)
  LLAMA_EMBED_PORT      listen port              (default 8890)
  EG2_DIM               truncation target dim    (default 512)
"""
import asyncio
import json
import math
import os
import threading
import time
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


# --- activity tracking + on-demand wake (feeds the console idle-sleep) ---
CONSOLE_URL = os.environ.get("KAI_CONSOLE_URL", "http://127.0.0.1:8891").rstrip("/")
WAKE_WAIT = float(os.environ.get("LLAMA_EMBED_WAKE_WAIT", "45"))
_STATE = {
    "last": time.time(),
    "count": 0,
    "waked": 0,
    "wake_last": 0.0,
    "backend": False,   # cached liveness, refreshed by _probe_loop
    "backend_ts": 0.0,
    "inflight": 0,      # live embedding requests
    "waking": False,    # a wake is in progress (single-flight)
}
_WAKE_LOCK = threading.Lock()
_WAKE = {"evt": None}   # single-flight gate so N concurrent requests wake the backend once


def _touch() -> None:
    """Only real embedding traffic is activity - /health and /_activity are not."""
    _STATE["last"] = time.time()
    _STATE["count"] += 1


def backend_up(timeout: float = 0.8) -> bool:
    try:
        with urllib.request.urlopen(BACKEND + "/health", timeout=timeout):
            return True
    except Exception:
        return False


def wake_backend() -> bool:
    """Backend asleep or down: ask the console to reload it, then wait.

    Single-flight: with N requests hitting a sleeping backend, exactly one of them drives the
    console call and the rest block on the same event, so we never spawn two llama-server
    processes or queue up N console requests.
    """
    if backend_up():
        return True
    with _WAKE_LOCK:
        evt = _WAKE["evt"]
        if evt is not None and not evt.is_set():
            driver = False
        else:
            evt = threading.Event()
            _WAKE["evt"] = evt
            driver = True
        _STATE["waking"] = True
    if not driver:
        evt.wait(WAKE_WAIT + 20)
        return backend_up()

    ok = False
    try:
        _STATE["wake_last"] = time.time()
        try:
            req = urllib.request.Request(
                CONSOLE_URL + "/api/action",
                data=json.dumps({"action": "wake-embed"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=WAKE_WAIT + 20).read()
        except Exception:
            pass
        deadline = time.time() + WAKE_WAIT
        while time.time() < deadline:
            if backend_up():
                _STATE["waked"] += 1
                ok = True
                break
            time.sleep(0.4)
    finally:
        _STATE["waking"] = False
        evt.set()
    return ok


def _probe_loop() -> None:
    """Keep backend liveness cached - probing inline made /_activity slow (0.8-7.5 s)."""
    global _STATE
    while True:
        try:
            _STATE["backend"] = backend_up()
            _STATE["backend_ts"] = time.time()
        except Exception:  # noqa: BLE001
            pass
        time.sleep(8.0)


threading.Thread(target=_probe_loop, daemon=True).start()


@app.get("/_activity")
async def _activity():
    return {
        "last": _STATE["last"],
        "idle": max(0.0, time.time() - _STATE["last"]),
        "count": _STATE["count"],
        "waked": _STATE["waked"],
        "wake_last": _STATE["wake_last"],
        "backend": _STATE["backend"],
        "backend_ts": _STATE["backend_ts"],
        "inflight": _STATE["inflight"],
        "waking": _STATE["waking"],
    }

ALLOWED_TYPES = ("text", "image_url", "input_audio", "video_url")


def prefix(text: str) -> str:
    """Mirror eg2_embedding_server.prefix(text, 'document')."""
    if text.startswith(QUERY_PREFIX) or text.startswith(DOC_PREFIX):
        return text
    return DOC_PREFIX + "" + DOC_INFIX + text


def _as_content_item(x):
    """Normalise one input element into a wrapped content dict, or None."""
    if isinstance(x, str):
        return {"content": [{"type": "text", "text": x}]}
    if isinstance(x, dict):
        if isinstance(x.get("content"), list):
            return x
        if x.get("type") in ALLOWED_TYPES:          # bare content part
            return {"content": [x]}
        if isinstance(x.get("text"), str):          # legacy {"text": ...}
            return {"content": [{"type": "text", "text": x["text"]}]}
    return None


def normalize_input(raw):
    """-> (items, error). items: list of {"content": [part, ...]}"""
    if isinstance(raw, (str, dict)):
        seq = [raw]
    elif isinstance(raw, list):
        seq = list(raw)
    else:
        return None, "input must be a string, an object with a content array, or an array of those"
    if not seq:
        return None, "input must be a non-empty string or array"
    items = []
    for idx, elem in enumerate(seq):
        item = _as_content_item(elem)
        if item is None:
            return None, f"input[{idx}] must be a string or an object with a content array"
        parts = item["content"]
        if not parts:
            return None, f"input[{idx}].content must be a non-empty array"
        for part in parts:
            if not isinstance(part, dict) or part.get("type") not in ALLOWED_TYPES:
                bad = part.get("type") if isinstance(part, dict) else type(part).__name__
                return None, (
                    f"input[{idx}].content[].type {bad!r} is not supported; allowed: "
                    + ", ".join(ALLOWED_TYPES)
                )
            if part["type"] == "input_audio":
                ia = part.get("input_audio")
                if not isinstance(ia, dict) or not (ia.get("data") or ia.get("url")):
                    return None, (
                        f"input[{idx}].content[].input_audio must carry "
                        "{data, format} or {url}; note llama.cpp rejects "
                        "'audio_url'/'audio', the key must be 'input_audio'"
                    )
        items.append({"content": parts})
    return items, None


def prefix_item(item: dict) -> dict:
    """EG2 instruction prefix applies to text parts only.

    Media vectors stay clean: prefixing an image or audio vector with
    "title: | text: " would pollute its semantics. Items made only of media
    parts are forwarded untouched.
    """
    parts = []
    for part in item["content"]:
        if part.get("type") == "text" and isinstance(part.get("text"), str):
            parts.append({"type": "text", "text": prefix(part["text"])})
        else:
            parts.append(part)
    return {"content": parts}


def modal_counts(items) -> dict:
    c = {t: 0 for t in ALLOWED_TYPES}
    for it in items:
        for part in it["content"]:
            t = part.get("type")
            if t in c:
                c[t] += 1
    return c


def to_backend_input(items):
    """Legacy-identical path for pure text; wrapped content arrays for media.

    A pure-text batch is sent as a plain list[str] exactly as before the
    multimodal change, so existing 512-dim vectors stay bit-for-bit identical.
    Any batch carrying media is sent as wrapped content arrays.
    """
    plain = all(
        len(it["content"]) == 1 and it["content"][0].get("type") == "text"
        for it in items
    )
    if plain:
        return [it["content"][0].get("text", "") for it in items]
    return items


def truncate_norm(vec: list[float]) -> list[float]:
    """MRL: keep the first TARGET_DIM components, then L2 renormalise."""
    v = vec[:TARGET_DIM]
    n = math.sqrt(sum(x * x for x in v))
    if n == 0.0:
        return v
    return [x / n for x in v]


def backend_embed(items: list) -> tuple[list[list[float]], dict]:
    payload = json.dumps({"model": BACKEND_MODEL, "input": to_backend_input(items)}).encode("utf-8")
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
    # Count the request as in-flight from the moment it arrives: the panel shows this, and the
    # console refuses a restart/stop while it is non-zero.
    _STATE["inflight"] += 1
    try:
        return await _embeddings(req)
    finally:
        _STATE["inflight"] = max(0, _STATE["inflight"] - 1)


async def _embeddings(req: dict):
    _touch()
    items, err = normalize_input(req.get("input", ""))
    if err:
        return JSONResponse(
            status_code=400,
            content={"error": {"message": err}},
        )
    # Everything below blocks on HTTP; run it off the event loop so /_activity, /health and the
    # console's polling still answer while a batch is being embedded (or a wake is in progress).
    if not await asyncio.to_thread(backend_up):
        if not await asyncio.to_thread(wake_backend):
            return JSONResponse(
                status_code=503,
                content={"error": {"message": f"embedding backend asleep and could not be woken at {BACKEND}"}},
            )
    try:
        vectors, usage = await asyncio.to_thread(
            backend_embed, [prefix_item(it) for it in items]
        )
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "replace")[:800]
        except Exception:
            pass
        return JSONResponse(
            status_code=502,
            content={"error": {"message": f"llama.cpp backend rejected the input ({exc.code}): {body}"}},
        )
    except urllib.error.URLError as exc:
        return JSONResponse(
            status_code=503,
            content={"error": {"message": f"llama.cpp backend unreachable at {BACKEND}: {exc}"}},
        )
    if len(vectors) != len(items):
        return JSONResponse(
            status_code=502,
            content={"error": {"message": f"backend returned {len(vectors)} vectors for {len(items)} inputs"}},
        )
    short = [i for i, v in enumerate(vectors) if len(v) < TARGET_DIM]
    if short:
        return JSONResponse(
            status_code=502,
            content={"error": {"message": f"backend returned vectors shorter than {TARGET_DIM} dims at index {short[:5]}"}},
        )
    usage = dict(usage or {})
    usage.setdefault("prompt_tokens", 0)
    usage.setdefault("total_tokens", 0)
    mods = modal_counts(items)
    if any(k != "text" and v for k, v in mods.items()):
        usage["input_modalities"] = mods
    return {
        "object": "list",
        "model": req.get("model", SERVED_MODEL),
        "data": [
            {"object": "embedding", "index": i, "embedding": truncate_norm(v)}
            for i, v in enumerate(vectors)
        ],
        "usage": usage,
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
