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
    * "video_url" is NOT forwarded as a video: llama.cpp rejects a video container
      ("Failed to load image or audio file"), there is no video tower in the mmproj.
      The frames are taken uniformly over the WHOLE clip (policy uniform-v2): 1 fps as the
      baseline, and once the clip is longer than the frame budget the step widens to
      duration / VIDEO_MAX_FRAMES, so the tail is covered as well. Details in the SAMPLING
      POLICY note next to the constants.
      Frame budget follows the shared 8192-token window: ~128 tokens per 896px frame on
      this backend, hence LLAMA_EMBED_VIDEO_MAX_FRAMES (default 48, ~6144 tokens) leaves
      ~2048 tokens of text headroom. 80 frames (10562 tokens) is refused outright.
      Tunables: LLAMA_EMBED_VIDEO_FPS / _MAX_FRAMES / _MAX_SEC / _MAX_SIDE / _JPEG_QUALITY
      (_MAX_SEC is a soft cap only, default 3600 s: it reports long clips, never truncates).
      TODO(2026-12-10): once torchcodec's ffmpeg DLLs are in place, switch the ST side to
      native "video" input and retire this shim. Kept here on purpose, see below.

Env:
  LLAMA_EMBED_BACKEND   backend base URL          (default http://127.0.0.1:8899)
  LLAMA_EMBED_PORT      listen port              (default 8890)
  EG2_DIM               truncation target dim    (default 512)
"""
import asyncio
import base64
import logging
import io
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

logger = logging.getLogger("llama_embed_proxy")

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
    "auto_wake": True,  # cached console idle policy, refreshed by _probe_loop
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


def _console_token() -> str:
    """Write-action token for POST /api/action, resolved exactly like the console:
    KAI_CONSOLE_TOKEN env wins, else the local token file. The wake call is a
    write action, so without this header the console answers 401 and the wake
    silently never happens. Empty string when no token is available."""
    env = os.environ.get("KAI_CONSOLE_TOKEN", "").strip()
    if env:
        return env
    token_file = os.environ.get("KAI_CONSOLE_TOKEN_FILE") or os.path.join(
        os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "kai-mode", "console-token.txt")
    try:
        with open(token_file, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _refresh_auto_wake_cache() -> None:
    """Refresh the cached console idle policy (auto_wake) from /api/status.

    /api/status takes ~2.5 s to build (it probes every service), so fetching it
    inside the wake path with a short timeout always fell back to 'allowed' and
    auto_wake=false was silently ignored (live-found 2026-12-18). The probe loop
    refreshes the cache every cycle instead; a failed refresh keeps the last
    known value. Staleness is bounded by one probe cycle (~8 s)."""
    try:
        with urllib.request.urlopen(CONSOLE_URL + "/api/status", timeout=10.0) as resp:
            body = json.loads(resp.read().decode("utf-8", "replace"))
        idle = body.get("idle") if isinstance(body, dict) else None
        if isinstance(idle, dict) and "auto_wake" in idle:
            _STATE["auto_wake"] = bool(idle["auto_wake"])
    except Exception:
        pass


def _auto_wake_allowed() -> bool:
    """Console idle policy: auto_wake=false means a sleeping backend stays asleep
    and the first request gets a 503 instead of a wake (design §4 invariant).
    Reads the probe-loop cache; defaults to allowed before the first refresh."""
    return bool(_STATE.get("auto_wake", True))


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
        if not _auto_wake_allowed():
            return False
        try:
            headers = {"Content-Type": "application/json"}
            tok = _console_token()
            if tok:
                headers["X-Kai-Token"] = tok
            req = urllib.request.Request(
                CONSOLE_URL + "/api/action",
                data=json.dumps({"action": "wake-embed"}).encode("utf-8"),
                headers=headers,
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
    """Keep backend liveness and the console auto_wake policy cached - probing
    inline made /_activity slow (0.8-7.5 s) and the status fetch too slow to
    gate a wake on."""
    global _STATE
    while True:
        try:
            _STATE["backend"] = backend_up()
            _STATE["backend_ts"] = time.time()
        except Exception:  # noqa: BLE001
            pass
        _refresh_auto_wake_cache()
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
        "active": _STATE["inflight"],
        "waking": _STATE["waking"],
    }

ALLOWED_TYPES = ("text", "image_url", "input_audio", "video_url")

# --- video -> frames (PyAV, whole-clip uniform sampling) ---------------------------
# llama.cpp has no video tower; the EG2 card defines video as frames sampled through the
# vision encoder at ~1 fps, ~140 tokens per frame, ~58 frames per clip, all sharing one
# 8192-token window. We do the sampling here and hand the backend plain image_url parts.
# Everything is failure-tolerant: a video that cannot be decoded raises a clear 400
# instead of silently producing a vector of nothing.
#
# SAMPLING POLICY (uniform-v2, 2026-12-11)
#   The old loop advanced at 1 fps from t=0 and stopped the moment the frame budget was
#   full, so a 30-minute clip was embedded from its first 48 seconds only and the tail
#   never reached the model. uniform-v2 spreads the SAME budget over the WHOLE clip:
#       step = max(1 / VIDEO_FPS, duration / VIDEO_MAX_FRAMES)
#       frame k at t = k * step,  k = 0 .. VIDEO_MAX_FRAMES-1
#   A clip of 48 s or less therefore stays exactly on the 1 fps baseline (step 1 s, every
#   second kept); anything longer keeps the same 48 frames and the same token budget but
#   widens the step until the sample reaches the last second of the clip. Nothing is cut.
#   Vectors stored before this change came from a prefix-only sample and are not
#   frame-for-frame comparable with new ones; VIDEO_SAMPLING_POLICY travels in /health so
#   a re-index decision can be made on evidence instead of a guess.
VIDEO_FPS = float(os.environ.get("LLAMA_EMBED_VIDEO_FPS", "1"))
# Measured on this backend (2026-12-10, -ub/-c 8192): a 896px frame costs ~128 tokens,
# so 48 frames is ~6144 tokens and leaves ~2048 tokens of text headroom inside the shared
# 8192 window. 60 frames still passed, 80 frames (10562 tokens) was refused outright.
# The official card caps a clip at ~58 frames (~8120 tokens), we stay under that.
VIDEO_MAX_FRAMES = int(os.environ.get("LLAMA_EMBED_VIDEO_MAX_FRAMES", "48"))
# Soft cap only - it no longer cuts anything. A clip longer than this is still covered end
# to end, just at a wider step (duration / VIDEO_MAX_FRAMES); the value exists to flag
# absurd inputs (multi-hour footage lands on one frame every few minutes) instead of
# dropping the tail the way the old 300 s hard cut did.
VIDEO_MAX_SECONDS = float(os.environ.get("LLAMA_EMBED_VIDEO_MAX_SEC", "3600"))
VIDEO_MAX_SIDE = int(os.environ.get("LLAMA_EMBED_VIDEO_MAX_SIDE", "896"))
VIDEO_JPEG_QUALITY = int(os.environ.get("LLAMA_EMBED_VIDEO_JPEG_QUALITY", "85"))
# Bumped whenever frame selection changes; travels in /health so stored vectors can be
# attributed to the policy that produced them.
VIDEO_SAMPLING_POLICY = "uniform-v2"


def _video_source(src: str):
    """data: URL -> bytes, http(s)/file/plain path -> str handed to PyAV/ffmpeg."""
    s = src.strip()
    if s.startswith("data:"):
        head, _, payload = s.partition(",")
        if ";base64" not in head:
            raise ValueError("data: URL must be base64 encoded")
        return base64.b64decode(payload)
    if s.startswith("file://"):
        return urllib.request.url2pathname(s[7:])
    return s


def _frame_part(frame) -> dict:
    """One decoded frame -> {"type":"image_url", "image_url":{"url": data:...}}."""
    img = frame.to_image().convert("RGB")
    w, h = img.size
    longest = max(w, h)
    if longest > VIDEO_MAX_SIDE:
        scale = VIDEO_MAX_SIDE / float(longest)
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=VIDEO_JPEG_QUALITY, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}


def _probe_duration(container, stream) -> float:
    """Clip length in seconds taken from the header, 0.0 when the container says nothing."""
    # Container level first: it survives VFR streams and missing per-stream durations.
    if container.duration:
        return float(container.duration) / 1_000_000.0  # av.time_base == 1e6
    if stream.duration and stream.time_base:
        return float(stream.duration * stream.time_base)
    return 0.0


def _scan_duration(source, av) -> float:
    """Last timestamp reached by a throw-away decode pass.

    Only runs when the header carried no duration at all: a second pass over the clip is
    the price of a correct uniform sample, and dropping back to prefix-only would silently
    reintroduce the bias this policy exists to remove.
    """
    last = 0.0
    opened = io.BytesIO(source) if isinstance(source, bytes) else source
    with av.open(opened) as container:
        if not container.streams.video:
            return 0.0
        stream = container.streams.video[0]
        for frame in container.decode(stream):
            if frame.pts is not None and stream.time_base is not None:
                last = max(last, float(frame.pts * stream.time_base))
            elif frame.time is not None:
                last = max(last, float(frame.time))
    return last


def sample_video_frames(src: str) -> list:
    """Decode `src` and return frames sampled uniformly over the WHOLE clip.

    step = max(1/VIDEO_FPS, duration/VIDEO_MAX_FRAMES); frame k is taken at t = k*step, so
    the budget bought by 896px/JPEG85 covers the entire timeline instead of only the first
    VIDEO_MAX_FRAMES seconds. See the SAMPLING POLICY note next to the constants.
    """
    import av  # imported lazily: text-only deployments must not need PyAV

    source = _video_source(src)
    target = max(1, VIDEO_MAX_FRAMES)
    floor_step = 1.0 / VIDEO_FPS if VIDEO_FPS > 0 else 1.0

    opened = io.BytesIO(source) if isinstance(source, bytes) else source
    with av.open(opened) as container:
        if not container.streams.video:
            raise ValueError("no video stream found")
        duration = _probe_duration(container, container.streams.video[0])
    if duration <= 0:
        duration = _scan_duration(source, av)

    if duration > 0:
        step = max(floor_step, duration / float(target))
    else:
        step = floor_step  # length unknown even after the scan: keep the 1 fps baseline
    if VIDEO_MAX_SECONDS > 0 and duration > VIDEO_MAX_SECONDS:
        logger.warning(
            "video is %.1fs, over the %.0fs soft cap; still covering the whole clip at "
            "one frame every %.1fs (policy %s)",
            duration, VIDEO_MAX_SECONDS, step, VIDEO_SAMPLING_POLICY,
        )

    parts = []
    next_t = 0.0
    opened = io.BytesIO(source) if isinstance(source, bytes) else source
    with av.open(opened) as container:
        if not container.streams.video:
            raise ValueError("no video stream found")
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"
        for frame in container.decode(stream):
            if frame.pts is not None and stream.time_base is not None:
                t = float(frame.pts * stream.time_base)
            else:
                t = next_t  # container without timestamps: fall back to frame order
            if t + 1e-6 < next_t:
                continue
            parts.append(_frame_part(frame))
            next_t += step
            if len(parts) >= target:
                break
    if not parts:
        raise ValueError("video decoded to zero frames")
    return parts


def expand_media(parts: list, idx: int) -> tuple[list, str | None]:
    """Rewrite video_url parts into uniformly sampled image_url parts. -> (parts, error)."""
    out = []
    for part in parts:
        if part.get("type") != "video_url":
            out.append(part)
            continue
        v = part.get("video_url")
        url = v.get("url") if isinstance(v, dict) else v
        if not isinstance(url, str) or not url.strip():
            return None, (
                f'input[{idx}].content[].video_url must carry {{"video_url": {{"url": ...}}}}'
            )
        try:
            frames = sample_video_frames(url)
        except Exception as exc:  # decode/ffmpeg/PyAV problems surface as a 400, not a 500
            return None, (
                f"input[{idx}].content[].video_url could not be sampled to frames: "
                f"{type(exc).__name__}: {exc}. The proxy samples video with PyAV "
                f"(policy {VIDEO_SAMPLING_POLICY}: {VIDEO_FPS:g} fps baseline, {VIDEO_MAX_FRAMES} "
                f"frames spread over the whole clip) and forwards image_url parts to llama.cpp."
            )
        out.extend(frames)
    return out, None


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
        # video_url -> 1-fps image_url parts, so the vision tower can take it
        parts, err = expand_media(parts, idx)
        if err:
            return None, err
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
        "video": {
            "policy": VIDEO_SAMPLING_POLICY,
            "fps_baseline": VIDEO_FPS,
            "max_frames": VIDEO_MAX_FRAMES,
            "soft_max_sec": VIDEO_MAX_SECONDS,
            "max_side": VIDEO_MAX_SIDE,
            "jpeg_quality": VIDEO_JPEG_QUALITY,
        },
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=LISTEN_PORT, log_level="info")
