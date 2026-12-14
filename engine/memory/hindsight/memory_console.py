"""kai-mode memory console - a thin, dependency-free control panel for the local memory stack.

Single file, Python stdlib only (http.server). Run it with pythonw.exe so it never shows a
console window. Serves one embedded page plus a small JSON API.

  GET  /              control panel (self-contained HTML/CSS/JS, no CDN, no build step)
  GET  /api/status    ports / health / GPU / active models
  GET  /api/models    *.gguf inventory under the llama.cpp models dir
  POST /api/action    {"action": "...", "model": "<file.gguf>"}

Actions: start-embed | stop-embed | restart-embed | set-model | memory-start | memory-stop

Everything binds to 127.0.0.1 only. Spawned children use CREATE_NO_WINDOW so no black
console flashes in the user's face.

Env overrides: KAI_CONSOLE_PORT, KAI_LLAMA_DIR, KAI_EMBED_PYTHON, KAI_HINDSIGHT_DIR
"""
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ----------------------------------------------------------------------------- config
CONSOLE_PORT = int(os.environ.get("KAI_CONSOLE_PORT", "8891"))

LLAMA_DIR = os.environ.get("KAI_LLAMA_DIR", r"D:\kaikaikid\tools\llama.cpp")
LLAMA_EXE = os.path.join(LLAMA_DIR, "llama-server.exe")
MODELS_DIR = os.path.join(LLAMA_DIR, "models")

# llama.cpp 对话后端（文本对话 / 视觉对话），与记忆栈的嵌入后端(8899)互相独立。
CHAT_PORT = int(os.environ.get("KAI_CHAT_PORT", "8080"))
CHAT_BATCH = os.path.join(LLAMA_DIR, "start-chat.bat")
DEFAULT_CHAT_SETTINGS = {"chat_model": None, "chat_ctx": 16384, "chat_mmproj": False}

HINDSIGHT_DIR = os.environ.get(
    "KAI_HINDSIGHT_DIR", r"D:\kaikaikid\tools\kai-mode\engine\memory\hindsight"
)
PROXY_PY = os.path.join(HINDSIGHT_DIR, "llama_embed_proxy.py")
START_PS1 = os.path.join(HINDSIGHT_DIR, "start-memory.ps1")
LOG_DIR = r"D:\kaikaikid\data\kai-mode\memory\logs"

# Each service of the stack can now be switched on its own from the panel.
# The venv holds hindsight-api.exe (8888) and the interpreter that runs ui-server.py (8889).
VENV_DIR = os.environ.get("KAI_HINDSIGHT_VENV") or r"D:\kaikaikid\tools\hindsight-venv"
API_EXE = os.path.join(VENV_DIR, "Scripts", "hindsight-api.exe")
VENV_PY = os.path.join(VENV_DIR, "Scripts", "python.exe")
UI_SCRIPT = os.path.join(HINDSIGHT_DIR, "ui-server.py")

# Persisted panel settings (idle-sleep policy + which extras to load + which model to wake with).
SETTINGS_FILE = os.path.join(os.path.dirname(LOG_DIR), "console-settings.json")
DEFAULT_SETTINGS = {
    "idle_minutes": 30,
    "auto_wake": True,
    "load_mmproj": False,
    "active_model": None,  # remembered so a wake reloads the model you picked, not the first .gguf
    "chat_model": None,  # llama.cpp 对话后端上次使用的模型
    "chat_ctx": 16384,
    "chat_mmproj": False,  # 对话模型是否挂多模态投影（gemma 视觉）
}


def _build_id() -> str:
    """Fingerprint of this file. The panel polls it and reloads itself when the code changes,
    so an open page never keeps showing stale markup after an edit."""
    try:
        st = os.stat(os.path.abspath(__file__))
        return "%x-%x" % (int(st.st_mtime), st.st_size)
    except OSError:  # noqa: BLE001
        return "dev"


BUILD = _build_id()

# The panel is driven from two places: its own origin, and the magpie artifact page, which runs
# in a sandboxed iframe and therefore sends `Origin: null`. Reflect those instead of `*`.
_ALLOWED = [
    o.strip()
    for o in os.environ.get("KAI_CONSOLE_ALLOWED_ORIGINS", "").split(",")
    if o.strip()
]
if not _ALLOWED:
    _ALLOWED = [
        "null",
        "http://127.0.0.1:%d" % CONSOLE_PORT,
        "http://localhost:%d" % CONSOLE_PORT,
        "http://127.0.0.1:3425",
        "http://localhost:3425",
    ]
ALLOW_ANY = "*" in _ALLOWED

# 写动作令牌（T9 #40）。只从本机文件读，**绝不进仓**：默认 %LOCALAPPDATA%\kai-mode\console-token.txt。
# 首次启动自动生成 32 字节随机串；KAI_CONSOLE_TOKEN 非空时优先用它（人工临时覆盖）。
# 令牌不可用时写动作一律拒绝（503），不存在"无令牌即放行"的分支。
CONSOLE_TOKEN_FILE = os.environ.get("KAI_CONSOLE_TOKEN_FILE") or os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "kai-mode",
    "console-token.txt",
)


def console_token(create=True):
    """读写动作令牌；返回空串表示不可用，调用方必须拒绝写动作。"""
    env = os.environ.get("KAI_CONSOLE_TOKEN", "").strip()
    if env:
        return env
    try:
        with open(CONSOLE_TOKEN_FILE, encoding="utf-8") as fh:
            tok = fh.read().strip()
        if tok:
            return tok
    except FileNotFoundError:
        pass
    except OSError:
        return ""
    if not create:
        return ""
    tok = secrets.token_urlsafe(32)
    try:
        parent = os.path.dirname(CONSOLE_TOKEN_FILE)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(CONSOLE_TOKEN_FILE, "w", encoding="utf-8") as fh:
            fh.write(tok + "\n")
        try:  # best effort: Windows ignores the mode, POSIX honours it
            os.chmod(CONSOLE_TOKEN_FILE, 0o600)
        except OSError:
            pass
    except OSError:
        return ""
    return tok


CONSOLE_TOKEN = console_token()

STARTUP_DIR = os.path.join(
    os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup"
)
AUTOSTART_VBS = os.path.join(STARTUP_DIR, "kai-mode-memory.vbs")

# System interpreter, deliberately NOT resolved through PATH: on this box `python` points at
# the host agent's own private runtime, whose path carries a version number and dies on the
# next host upgrade. pythonw.exe keeps the child window-less.
_SYS_PY_DIRS = [
    os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Programs\Python\Python312"),
    r"C:\Python312",
    r"C:\Program Files\Python312",
]


def _pick_interpreter() -> str:
    override = os.environ.get("KAI_EMBED_PYTHON")
    if override and os.path.isfile(override):
        return override
    for d in _SYS_PY_DIRS:
        exe = os.path.join(d, "pythonw.exe")
        if os.path.isfile(exe):
            return exe
    for d in _SYS_PY_DIRS:
        exe = os.path.join(d, "python.exe")
        if os.path.isfile(exe):
            return exe
    return sys.executable


EMBED_PY = _pick_interpreter()

EMBED_PORT = 8899
PROXY_PORT = 8890
API_PORT = 8888
UI_PORT = 8889

CREATE_NO_WINDOW = 0x08000000

# ----------------------------------------------------------------------------- helpers


def http_json(url: str, timeout: float = 2.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001 - panel must never crash on a dead service
        return {"_error": str(exc)}


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.35)
        return s.connect_ex(("127.0.0.1", port)) == 0


def pid_on_port(port: int):
    try:
        out = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True,
            text=True,
            timeout=6,
            creationflags=CREATE_NO_WINDOW,
        ).stdout
    except Exception:  # noqa: BLE001
        return None
    needle = ":%d" % port
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[3].upper() != "LISTENING":
            continue
        local = parts[1]
        if local.endswith(needle):
            try:
                return int(parts[4])
            except ValueError:
                continue
    return None


def kill_pid(pid) -> bool:
    if not pid:
        return False
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            timeout=10,
            creationflags=CREATE_NO_WINDOW,
        )
        return True
    except Exception:  # noqa: BLE001
        return False


def stop_port(port: int) -> bool:
    pid = pid_on_port(port)
    if not pid:
        return False
    kill_pid(pid)
    for _ in range(30):
        if not port_open(port):
            return True
        time.sleep(0.1)
    return False


_gpu_cache = {"ts": 0.0, "data": None}


def gpu_info():
    now = time.time()
    if _gpu_cache["data"] is not None and now - _gpu_cache["ts"] < 3:
        return _gpu_cache["data"]
    try:
        out = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=6,
            creationflags=CREATE_NO_WINDOW,
        ).stdout.strip()
        name, used, total, util = [x.strip() for x in out.splitlines()[0].split(",")]
        data = {
            "name": name,
            "used_mb": int(float(used)),
            "total_mb": int(float(total)),
            "util_pct": int(float(util)),
            "pct": round(float(used) / max(float(total), 1) * 100),
        }
    except Exception:  # noqa: BLE001
        data = None
    _gpu_cache.update(ts=now, data=data)
    return data


def _basename(p: str) -> str:
    return os.path.basename(p.replace("\\", "/")) if p else ""


def backend_props():
    """llama-server /props -> model path actually loaded."""
    props = http_json("http://127.0.0.1:%d/props" % EMBED_PORT, timeout=1.5)
    if "_error" in props:
        return None
    path = props.get("model_path") or props.get("model_alias") or ""
    return {"path": path, "file": _basename(path)}


def list_models():
    out = []
    if not os.path.isdir(MODELS_DIR):
        return out
    for name in sorted(os.listdir(MODELS_DIR)):
        if not name.lower().endswith(".gguf"):
            continue
        full = os.path.join(MODELS_DIR, name)
        low = name.lower()
        if "mmproj" in low:
            kind = "projector"
        elif "embed" in low:
            kind = "embed"
        else:
            kind = "chat"
        try:
            size = os.path.getsize(full)
        except OSError:
            size = 0
        out.append(
            {
                "file": name,
                "path": full,
                "size_gb": round(size / 1024 ** 3, 2),
                "kind": kind,
                "mmproj": _find_mmproj(name) if kind == "embed" else None,
            }
        )
    return out


def _find_mmproj(model_name: str):
    """embeddinggemma-2-Q8_0.gguf -> mmproj-embeddinggemma-2-Q8_0.gguf if present."""
    cand = os.path.join(MODELS_DIR, "mmproj-" + model_name)
    return cand if os.path.isfile(cand) else None


def status():
    services = []

    def add(key, name, port, hint):
        opened = port_open(port)
        services.append(
            {
                "key": key,
                "name": name,
                "port": port,
                "up": opened,
                "pid": pid_on_port(port) if opened else None,
                "hint": hint,
            }
        )

    add("console", "控制台", CONSOLE_PORT, "本页面")
    add("proxy", "嵌入代理 (OpenAI 兼容)", PROXY_PORT, "512 维出口")
    add("embed", "llama.cpp 嵌入后端", EMBED_PORT, "GGUF 推理")
    add("api", "Hindsight API", API_PORT, "记忆检索")
    add("ui", "记忆审阅 UI", UI_PORT, "原版页面")
    add("chat", "llama.cpp 对话后端", CHAT_PORT, "对话 / 视觉")

    health = {}
    if services[1]["up"]:
        health["proxy"] = http_json("http://127.0.0.1:%d/health" % PROXY_PORT)
    if services[2]["up"]:
        props = http_json("http://127.0.0.1:%d/props" % EMBED_PORT, timeout=1.5)
        health["embed"] = {
            "model": _basename(props.get("model_path", "")) if "_error" not in props else None,
            "ctx": (props.get("default_generation_settings") or {}).get("n_ctx")
            if "_error" not in props
            else None,
        }
    if services[3]["up"]:
        health["api"] = http_json("http://127.0.0.1:%d/health" % API_PORT)
    chat_now = chat_props()
    if chat_now:
        health["chat"] = chat_now

    active = backend_props()
    return {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "build": BUILD,
        "autostart": os.path.isfile(AUTOSTART_VBS),
        "services": services,
        "health": health,
        "gpu": gpu_info(),
        "active_embed_model": active,
        "proxy_dim": (health.get("proxy") or {}).get("dim"),
        "interpreter": EMBED_PY,
        "logs": LOG_DIR,
        "models_dir": MODELS_DIR,
        "chat_port": CHAT_PORT,
        "chat_model": chat_now,
        "chat_job": chat_job_snapshot(),
        "chat_cfg": {
            "model": load_settings()["chat_model"],
            "ctx": load_settings()["chat_ctx"],
            "mmproj": load_settings()["chat_mmproj"],
            "default": _default_chat_model(),
        },
        "idle": idle_state(),
        "job": job_snapshot(),
    }


# ----------------------------------------------------------------------------- actions


def _spawn(args, cwd, log_name):
    os.makedirs(LOG_DIR, exist_ok=True)
    out = open(os.path.join(LOG_DIR, log_name + ".log"), "ab")
    err = open(os.path.join(LOG_DIR, log_name + ".err.log"), "ab")
    try:
        return subprocess.Popen(
            args,
            cwd=cwd,
            stdout=out,
            stderr=err,
            stdin=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            close_fds=True,
        )
    finally:  # the child keeps its own duplicates; drop ours so no handle leaks
        out.close()
        err.close()


def start_embed_backend(model_file: str | None = None):
    if port_open(EMBED_PORT):
        return False, "嵌入后端已在 %d 运行" % EMBED_PORT
    model_file = model_file or _default_embed_model()
    if not model_file:
        return False, "models 目录下没有可用的嵌入模型"
    model_path = model_file if os.path.isabs(model_file) else os.path.join(MODELS_DIR, model_file)
    if not os.path.isfile(model_path):
        return False, "模型不存在: %s" % model_path
    args = [
        LLAMA_EXE,
        "-m",
        model_path,
        "--embeddings",
        "--pooling",
        "mean",
        "--embd-normalize",
        "2",
        "-c",
        "4096",
        "-ngl",
        "99",
        "--host",
        "127.0.0.1",
        "--port",
        str(EMBED_PORT),
    ]
    if not os.path.isfile(LLAMA_EXE):
        return False, "找不到 llama-server.exe: %s" % LLAMA_EXE
    mmproj = _find_mmproj(_basename(model_path)) if load_settings()["load_mmproj"] else None
    plan = []
    if mmproj:
        with_mm = list(args)
        with_mm[2:2] = ["--mmproj", mmproj]
        plan.append((with_mm, 24, "，含多模态投影"))
    plan.append((args, 240, ""))
    for idx, (argv, tries, tag) in enumerate(plan):
        _spawn(argv, LLAMA_DIR, "llama-embed")
        for _ in range(tries):
            if port_open(EMBED_PORT):
                save_settings({"active_model": _basename(model_path)})
                return True, "嵌入后端已启动 (%s%s)" % (_basename(model_path), tag)
            time.sleep(0.5)
        if idx == 0:
            # this llama-server build does not know --mmproj: remember and retry plainly
            save_settings({"load_mmproj": False})
    return False, "启动超时，见 %s\\llama-embed.err.log" % LOG_DIR


def _default_embed_model():
    for m in list_models():
        if m["kind"] == "embed":
            return m["file"]
    return None


# --------------------------------------------------------------- llama.cpp 对话后端 (8080)
CHAT_JOB = {"running": False, "label": "", "since": 0.0, "last": ""}


def chat_props():
    """8080 上实际加载的对话模型。"""
    props = http_json("http://127.0.0.1:%d/props" % CHAT_PORT, timeout=1.5)
    if "_error" in props:
        return None
    path = props.get("model_path") or props.get("model_alias") or ""
    gen = props.get("default_generation_settings") or {}
    return {"path": path, "file": _basename(path), "ctx": gen.get("n_ctx")}


def _default_chat_model():
    cfg = load_settings()
    if cfg["chat_model"] and os.path.isfile(os.path.join(MODELS_DIR, cfg["chat_model"])):
        return cfg["chat_model"]
    chats = [m for m in list_models() if m["kind"] == "chat"]
    chats.sort(key=lambda m: m["size_gb"], reverse=True)
    return chats[0]["file"] if chats else None


def start_chat_backend(model_file: str | None = None):
    """起 llama.cpp 对话后端（8080）。与嵌入后端 8899 完全独立，可同时运行。"""
    if port_open(CHAT_PORT):
        return False, "对话后端已在 %d 运行" % CHAT_PORT
    model_file = model_file or _default_chat_model()
    if not model_file:
        return False, "models 目录下没有可用的对话模型"
    model_path = model_file if os.path.isabs(model_file) else os.path.join(MODELS_DIR, model_file)
    if not os.path.isfile(model_path):
        return False, "模型不存在: %s" % model_path
    if not os.path.isfile(LLAMA_EXE):
        return False, "找不到 llama-server.exe: %s" % LLAMA_EXE
    cfg = load_settings()
    args = [
        LLAMA_EXE,
        "-m",
        model_path,
        "-c",
        str(cfg["chat_ctx"]),
        "-ngl",
        "99",
        "--flash-attn",
        "on",
        "--jinja",
        "--host",
        "127.0.0.1",
        "--port",
        str(CHAT_PORT),
    ]
    mm = _find_mmproj(_basename(model_path)) if cfg["chat_mmproj"] else None
    if mm:
        args[2:2] = ["--mmproj", mm]
    _spawn(args, LLAMA_DIR, "llama-chat")
    save_settings({"chat_model": _basename(model_path)})
    for _ in range(400):  # 6.5 GB 级别的模型加载可达两分钟
        if port_open(CHAT_PORT):
            return True, "对话后端已启动 (%s%s)" % (
                _basename(model_path),
                "，含多模态投影" if mm else "",
            )
        time.sleep(0.3)
    return False, "启动超时，见 %s\\llama-chat.err.log" % LOG_DIR


def stop_chat():
    if not port_open(CHAT_PORT):
        return False, "对话后端本就未运行"
    stop_port(CHAT_PORT)
    return True, "对话后端已停止"


def _chat_worker(model_file, action):
    CHAT_JOB.update({"running": True, "label": action, "since": time.time(), "last": ""})
    try:
        if action == "重启对话后端":
            stop_chat()
            time.sleep(0.6)
        ok, msg = start_chat_backend(model_file)
        CHAT_JOB["last"] = msg
    except Exception as exc:  # noqa: BLE001
        CHAT_JOB["last"] = "失败: %s" % exc
    finally:
        CHAT_JOB["running"] = False


def chat_job_snapshot():
    snap = dict(CHAT_JOB)
    if snap["running"] and snap["since"]:
        snap["elapsed"] = round(time.time() - snap["since"], 1)
    return snap


def start_proxy():
    if port_open(PROXY_PORT):
        return False, "代理已在 %d 运行" % PROXY_PORT
    if not os.path.isfile(PROXY_PY):
        return False, "找不到代理脚本: %s" % PROXY_PY
    _spawn([EMBED_PY, PROXY_PY], HINDSIGHT_DIR, "embed-proxy")
    for _ in range(120):
        if port_open(PROXY_PORT):
            return True, "代理已启动 (%d)" % PROXY_PORT
        time.sleep(0.25)
    return False, "代理启动超时，见 %s\\embed-proxy.err.log" % LOG_DIR


def load_settings() -> dict:
    s = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            s.update(json.load(fh) or {})
    except Exception:  # noqa: BLE001 - first run, or a hand-edited file
        pass
    try:
        s["idle_minutes"] = max(0, min(1440, int(s.get("idle_minutes", 30))))
    except Exception:  # noqa: BLE001
        s["idle_minutes"] = 30
    s["auto_wake"] = bool(s.get("auto_wake", True))
    s["load_mmproj"] = bool(s.get("load_mmproj", False))
    am = s.get("active_model")
    s["active_model"] = am if isinstance(am, str) and am.strip() else None
    cm = s.get("chat_model")
    s["chat_model"] = cm if isinstance(cm, str) and cm.strip() else None
    try:
        s["chat_ctx"] = max(1024, min(131072, int(s.get("chat_ctx", 16384))))
    except Exception:  # noqa: BLE001
        s["chat_ctx"] = 16384
    s["chat_mmproj"] = bool(s.get("chat_mmproj", False))
    return s


def save_settings(patch: dict) -> dict:
    s = load_settings()
    for k in ("idle_minutes", "auto_wake", "load_mmproj", "chat_ctx", "chat_mmproj"):
        if k in patch:
            s[k] = patch[k]
    for k in ("active_model", "chat_model"):
        if k in patch:
            s[k] = (patch[k] or None)
    s["idle_minutes"] = max(0, min(1440, int(s["idle_minutes"])))
    s["chat_ctx"] = max(1024, min(131072, int(s["chat_ctx"])))
    s["chat_mmproj"] = bool(s["chat_mmproj"])
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
        json.dump(s, fh, ensure_ascii=False, indent=2)
    return s


def proxy_activity() -> dict:
    """Last embedding request seen by the proxy; {} when the proxy is down."""
    act = http_json("http://127.0.0.1:%d/_activity" % PROXY_PORT, timeout=1.5)
    if not isinstance(act, dict) or "_error" in act:
        return {}
    return act


def idle_state() -> dict:
    """What the panel needs to explain the sleep policy and the current countdown."""
    cfg = load_settings()
    act = proxy_activity()
    idle = act.get("idle")
    limit = cfg["idle_minutes"] * 60
    backend_up = port_open(EMBED_PORT)
    return {
        "minutes": cfg["idle_minutes"],
        "auto_wake": cfg["auto_wake"],
        "load_mmproj": cfg["load_mmproj"],
        "idle_sec": None if idle is None else round(float(idle), 1),
        "requests": act.get("count", 0),
        "waked": act.get("waked", 0),
        "inflight": act.get("inflight", 0),
        "waking": bool(act.get("waking")),
        "proxy_up": port_open(PROXY_PORT),
        "active_model": cfg["active_model"],
        "limit_sec": limit,
        "backend_up": backend_up,
        # proxy alive but model unloaded => the next request has to cold-start it
        "asleep": bool(limit) and (not backend_up) and port_open(PROXY_PORT),
        "settings_file": SETTINGS_FILE,
    }


def stop_backend_only():
    if not port_open(EMBED_PORT):
        return False, ["嵌入后端本就未运行"]
    stop_port(EMBED_PORT)
    return True, ["嵌入后端已停止，模型已从显存卸载"]


def start_api():
    if port_open(API_PORT):
        return False, ["Hindsight API 已在 %d 运行" % API_PORT]
    if not os.path.isfile(API_EXE):
        return False, ["找不到 hindsight-api.exe: %s" % API_EXE]
    if not os.path.isfile(START_PS1):
        return False, ["找不到 start-memory.ps1: %s" % START_PS1]
    # The API refuses to boot without the HINDSIGHT_API_* block (LLM key, pg0 URL, embedding
    # endpoint). That block lives in start-memory.ps1, so reuse it via -Only api instead of
    # keeping a second copy of the env here.
    _spawn(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", START_PS1, "-Only", "api"],
        HINDSIGHT_DIR,
        "hindsight-api",
    )
    for _ in range(260):
        if port_open(API_PORT):
            return True, ["Hindsight API 已启动 (%d)" % API_PORT]
        time.sleep(0.5)
    return False, [
        "API 启动超时，见 %s\\hindsight-api.err.log" % LOG_DIR,
        "提示：该服务依赖 start-memory.ps1 里的 HINDSIGHT_API_* 环境变量",
    ]


def stop_api():
    if not port_open(API_PORT):
        return False, ["Hindsight API 本就未运行"]
    stop_port(API_PORT)
    return True, ["Hindsight API 已停止"]


def start_ui():
    if port_open(UI_PORT):
        return False, ["审阅 UI 已在 %d 运行" % UI_PORT]
    if not os.path.isfile(VENV_PY):
        return False, ["找不到 venv python: %s" % VENV_PY]
    if not os.path.isfile(UI_SCRIPT):
        return False, ["找不到 ui-server.py: %s" % UI_SCRIPT]
    _spawn([VENV_PY, UI_SCRIPT], HINDSIGHT_DIR, "ui-server")
    for _ in range(120):
        if port_open(UI_PORT):
            return True, ["审阅 UI 已启动 (%d)" % UI_PORT]
        time.sleep(0.5)
    return False, ["UI 启动超时，见 %s\\ui-server.err.log" % LOG_DIR]


def stop_ui():
    if not port_open(UI_PORT):
        return False, ["审阅 UI 本就未运行"]
    stop_port(UI_PORT)
    return True, ["审阅 UI 已停止"]


def _idle_watchdog():
    """Unload the embedding model after N idle minutes; the first request afterwards wakes it."""
    time.sleep(20)
    while True:
        try:
            limit = load_settings()["idle_minutes"] * 60
            if limit and port_open(EMBED_PORT) and port_open(PROXY_PORT):
                idle = proxy_activity().get("idle")
                if idle is not None and float(idle) >= limit:
                    stop_port(EMBED_PORT)
        except Exception:  # noqa: BLE001 - a watchdog must never take the panel down
            pass
        time.sleep(15)

# ------------------------------------------------------------------- background jobs
# Long start-ups (llama.cpp needs ~40 s to map the GGUF, the API another ~10 s) must not
# block the page, so the stack buttons return immediately and the browser polls /api/status.
_JOB = {"id": 0, "running": False, "label": "", "msgs": [], "since": 0.0, "elapsed": None}
_JOB_LOCK = threading.Lock()


def job_snapshot() -> dict:
    with _JOB_LOCK:
        return {
            "id": _JOB["id"],
            "running": _JOB["running"],
            "label": _JOB["label"],
            "msgs": list(_JOB["msgs"])[-6:],
            "since": _JOB["since"],
            "elapsed": _JOB["elapsed"],
        }


def _job_begin(label: str):
    with _JOB_LOCK:
        if _JOB["running"]:
            return False, "已有任务在执行：%s" % _JOB["label"]
        _JOB.update(
            id=_JOB["id"] + 1, running=True, label=label, msgs=[], since=time.time(), elapsed=None
        )
        return True, ""


def _job_push(msg: str):
    with _JOB_LOCK:
        _JOB["msgs"].append(msg)
        if len(_JOB["msgs"]) > 40:
            del _JOB["msgs"][:-40]


def _job_end():
    with _JOB_LOCK:
        _JOB["running"] = False
        _JOB["elapsed"] = round(time.time() - _JOB["since"], 1)


def _stack_worker(model: str | None, restart: bool):
    try:
        if restart:
            _job_push("先停止 8899 / 8890 / 8888 / 8889 …")
            for port in (UI_PORT, API_PORT, PROXY_PORT, EMBED_PORT):
                stop_port(port)
            time.sleep(0.8)
            _job_push("四个服务已停止（控制台 8891 保留）")
        for name, fn in (
            ("llama.cpp 嵌入后端 (8899)", lambda: start_embed_backend(model)),
            ("嵌入代理 (8890)", start_proxy),
            ("Hindsight API (8888)", start_api),
            ("记忆审阅 UI (8889)", start_ui),
        ):
            _job_push("正在启动 %s …" % name)
            try:
                _ok, msg = fn()
            except Exception as exc:  # noqa: BLE001
                msg = "异常：%s" % exc
            for line in msg if isinstance(msg, (list, tuple)) else [msg]:
                _job_push("%s → %s" % (name, line))
        online = [p for p in (EMBED_PORT, PROXY_PORT, API_PORT, UI_PORT) if port_open(p)]
        _job_push("完成：%d/4 在线" % len(online))
    finally:
        _job_end()


def _inflight() -> int:
    """How many embedding requests the proxy is currently serving."""
    try:
        return int(proxy_activity().get("inflight") or 0)
    except Exception:  # noqa: BLE001
        return 0


def open_folder(path: str):
    try:
        os.makedirs(path, exist_ok=True)
        subprocess.Popen(["explorer", os.path.normpath(path)])
        return True, ["已打开 %s" % path]
    except Exception as exc:  # noqa: BLE001
        return False, [str(exc)]


def set_autostart(on: bool):
    """Drop/remove a .vbs in the Startup folder that brings the whole stack up silently."""
    if on:
        if not os.path.isfile(START_PS1):
            return False, ["找不到启动脚本: %s" % START_PS1]
        os.makedirs(STARTUP_DIR, exist_ok=True)
        quoted = START_PS1.replace("'", "''")
        body = (
            "' kai-mode memory stack - silent autostart (written by the memory console)\n"
            'Set sh = CreateObject("WScript.Shell")\n'
            'sh.Run "powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File '
            '""' + quoted + '""", 0, False\n'
        )
        with open(AUTOSTART_VBS, "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(body)
        return True, ["已开启开机自启（登录后自动拉起全栈），文件：%s" % AUTOSTART_VBS]
    if os.path.isfile(AUTOSTART_VBS):
        os.remove(AUTOSTART_VBS)
        return True, ["已关闭开机自启"]
    return False, ["开机自启本就未开启"]


def do_action(action: str, model: str | None, options: dict | None = None):
    if action in ("start-stack", "restart-stack"):
        if action == "restart-stack":
            force = bool((options or {}).get("force"))
            busy = _inflight()
            if busy and not force:
                return False, ["有 %d 个向量请求正在处理，已取消重启；再点一次即为强制重启" % busy]
        label = "全栈启动" if action == "start-stack" else "全栈重启"
        ok, why = _job_begin(label)
        if not ok:
            return False, [why]
        threading.Thread(
            target=_stack_worker, args=(model, action == "restart-stack"), daemon=True
        ).start()
        return True, [label + "已开始（嵌入后端约需 40 秒），本页每 3 秒自动刷新进度"]
    if action == "stop-stack":
        msgs = []
        for port, name in (
            (UI_PORT, "审阅 UI"),
            (API_PORT, "记忆 API"),
            (PROXY_PORT, "嵌入代理"),
            (EMBED_PORT, "嵌入后端"),
        ):
            msgs.append("%s 已停止" % name if stop_port(port) else "%s 本就未运行" % name)
        msgs.append("控制台 8891 保留（本页面要靠它）")
        return True, msgs
    if action == "open-logs":
        return open_folder(LOG_DIR)
    if action == "open-models":
        return open_folder(MODELS_DIR)
    if action == "autostart":
        return set_autostart(bool((options or {}).get("on")))
    if action == "start-backend":
        ok, msg = start_embed_backend(model)
        return ok, [msg]
    if action == "stop-backend":
        return stop_backend_only()
    if action == "wake-embed":
        # the proxy calls this on the first request after an idle unload
        if port_open(EMBED_PORT):
            return True, ["后端已就绪"]
        ok, msg = start_embed_backend(model)
        return ok, [msg]
    if action == "start-proxy":
        ok, msg = start_proxy()
        return ok, [msg]
    if action == "stop-proxy":
        if not port_open(PROXY_PORT):
            return False, ["嵌入代理本就未运行"]
        stop_port(PROXY_PORT)
        return True, ["嵌入代理已停止"]
    if action == "start-api":
        return start_api()
    if action == "stop-api":
        return stop_api()
    if action == "start-ui":
        return start_ui()
    if action == "stop-ui":
        return stop_ui()
    if action == "settings":
        cfg = save_settings(options or {})
        return True, [
            "已保存：休眠 %s，自动唤醒 %s，多模态投影 %s"
            % (
                ("%d 分钟无请求后休眠" % cfg["idle_minutes"]) if cfg["idle_minutes"] else "不自动休眠",
                "开" if cfg["auto_wake"] else "关",
                "加载" if cfg["load_mmproj"] else "不加载",
            )
        ]
    if action in ("start-chat", "restart-chat"):
        if action == "start-chat" and port_open(CHAT_PORT):
            return False, ["对话后端已在 %d 运行" % CHAT_PORT]
        if CHAT_JOB["running"]:
            return False, ["已有对话后端任务在跑，等它结束"]
        pick = model or _default_chat_model()
        name = _basename(pick or "")
        entry = next((m for m in list_models() if m["file"] == name), None)
        if not entry or entry["kind"] != "chat":
            return False, ["%s 不是可用的对话模型（只接受 chat 类 GGUF）" % (name or "未指定模型")]
        label = "启动对话后端" if action == "start-chat" else "重启对话后端"
        threading.Thread(target=_chat_worker, args=(name, label), daemon=True).start()
        return True, [label + "已开始（大模型加载需 20~120 秒），本页自动刷新"]
    if action == "stop-chat":
        ok, msg = stop_chat()
        return ok, [msg]
    if action == "set-chat-model":
        if not model:
            return False, ["未指定模型"]
        name = _basename(model)
        entry = next((m for m in list_models() if m["file"] == name), None)
        if not entry:
            return False, ["models 目录下没有 %s" % name]
        if entry["kind"] == "projector":
            return False, ["%s 是多模态投影器，不能当主模型（要用 --mmproj 挂上去）" % name]
        if entry["kind"] == "embed":
            return False, ["%s 是嵌入模型，只能给记忆栈 8899 用" % name]
        if CHAT_JOB["running"]:
            return False, ["已有对话后端任务在跑，等它结束"]
        save_settings({"chat_model": name})
        if port_open(CHAT_PORT):
            threading.Thread(
                target=_chat_worker, args=(name, "重启对话后端"), daemon=True
            ).start()
            return True, ["已记住该模型，正在重启对话后端加载它"]
        return True, ["已选为对话模型（%s），点启动即加载" % name]
    if action == "chat-settings":
        cfg = save_settings(options or {})
        return True, [
            "对话后端：模型 %s，上下文 %d，多模态投影 %s"
            % (cfg["chat_model"] or "默认最大的 chat 模型", cfg["chat_ctx"], "开" if cfg["chat_mmproj"] else "关")
            + ("；重启对话后端后生效" if port_open(CHAT_PORT) else "")
        ]
    if action == "start-embed":
        ok1, m1 = start_embed_backend(model)
        ok2, m2 = start_proxy()
        return ok1 or ok2, [m1, m2]
    if action == "stop-embed":
        a = stop_port(PROXY_PORT)
        b = stop_port(EMBED_PORT)
        return (a or b), ["代理已停止" if a else "代理本就未运行", "后端已停止" if b else "后端本就未运行"]
    if action == "restart-embed":
        force = bool((options or {}).get("force"))
        busy = _inflight()
        if busy and not force:
            return False, ["有 %d 个向量请求正在处理，已取消重启；再点一次即为强制重启" % busy]
        stop_port(PROXY_PORT)
        stop_port(EMBED_PORT)
        time.sleep(0.6)
        ok1, m1 = start_embed_backend(model)
        ok2, m2 = start_proxy()
        return ok1 and ok2, [m1, m2]
    if action == "set-model":
        if not model:
            return False, ["未指定模型"]
        force = bool((options or {}).get("force"))
        busy = _inflight()
        if busy and not force:
            return False, ["有 %d 个向量请求正在处理，已取消切换；再点一次即为强制切换" % busy]
        stop_port(PROXY_PORT)
        stop_port(EMBED_PORT)
        time.sleep(0.6)
        ok1, m1 = start_embed_backend(model)
        ok2, m2 = start_proxy()
        return ok1 and ok2, [m1, m2]
    if action in ("memory-start", "memory-stop"):
        # -KeepConsole so this page survives its own "stop" click and can report the outcome.
        flag = [] if action == "memory-start" else ["-Stop", "-KeepConsole"]
        try:
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-WindowStyle",
                    "Hidden",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    START_PS1,
                ]
                + flag,
                capture_output=True,
                timeout=300,
                creationflags=CREATE_NO_WINDOW,
            )
            return True, ["记忆服务指令已下发"]
        except Exception as exc:  # noqa: BLE001
            return False, [str(exc)]
    return False, ["未知操作: %s" % action]


# ----------------------------------------------------------------------------- page
PAGE = """<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><title>kai-mode 控制台 · 记忆栈 + llama.cpp</title>
<style>
:root{--bg:#0f1115;--card:#171a21;--line:#242936;--fg:#e6e9ef;--dim:#8b93a7;--ok:#3ddc84;--bad:#ff5c5c;--warn:#ffb020;--acc:#4c8dff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:13px/1.55 "Segoe UI","Microsoft YaHei",sans-serif;padding:16px}
h1{font-size:15px;margin:0 0 3px}
.sub{color:var(--dim);font-size:12px;margin-bottom:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:12px}
.card h2{font-size:12px;color:var(--dim);font-weight:600;margin:0 0 10px;letter-spacing:.04em}
.row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 0;border-bottom:1px dashed var(--line)}
.row:last-child{border-bottom:0}
.dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:7px;background:var(--bad)}
.dot.on{background:var(--ok)}
.mono{font-family:Consolas,monospace}
button{background:#222836;color:var(--fg);border:1px solid var(--line);border-radius:7px;padding:6px 11px;font-size:12px;cursor:pointer}
button:hover:not(:disabled){border-color:var(--acc)}
button:disabled{opacity:.4;cursor:not-allowed}
button.pri{background:var(--acc);border-color:var(--acc);color:#fff}
button.dan{background:#2a1a1c;border-color:#5a2b2f;color:#ff9a9a}
button.sm{padding:4px 9px;font-size:11.5px}
.btnrow{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.btnrow:last-child{margin-bottom:0}
.grp{font-size:11px;color:var(--dim);min-width:64px;padding-top:7px}
.gline{display:flex;gap:10px;align-items:flex-start}
.gline+.gline{margin-top:6px}
svg{display:block}
select{background:#222836;color:var(--fg);border:1px solid var(--line);border-radius:7px;padding:6px 8px;font-size:12px;max-width:100%}
.note{color:var(--dim);font-size:12px;line-height:1.75}
.note b{color:var(--fg);font-weight:600}
.note code{background:#222836;padding:1px 5px;border-radius:4px;font-family:Consolas,monospace;font-size:11.5px;color:#b9c6e0}
.bar{height:4px;background:#222836;border-radius:3px;overflow:hidden;margin-top:7px}
.bar>i{display:block;height:100%;background:var(--warn);width:0;transition:.4s}
.bar>i.ok{background:var(--ok)}
#banner{display:none;background:#3a2318;border:1px solid #6b4423;color:#ffca7a;border-radius:9px;padding:9px 12px;margin-bottom:12px;font-size:12px}
#jobbox{display:none;background:#131b29;border:1px solid #23334d;border-radius:9px;padding:9px 12px;margin-bottom:12px;font-size:12px}
#jobbox.off{background:#141821;border-color:var(--line)}
#jobbox .jl{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:6px}
#jobbox .jt{font-weight:600}
#jobbox .m{font-family:Consolas,monospace;font-size:11px;color:#9fb0cc;line-height:1.65;word-break:break-all}
.bar>i.run{background:var(--acc);width:100%;animation:kzpulse 1.1s ease-in-out infinite}
@keyframes kzpulse{0%,100%{opacity:.3}50%{opacity:1}}
#toast{position:fixed;left:50%;transform:translateX(-50%);bottom:18px;background:#222836;border:1px solid var(--line);color:var(--fg);padding:9px 14px;border-radius:9px;font-size:12px;opacity:0;transition:.22s;pointer-events:none;max-width:88vw;z-index:9}
#toast.show{opacity:1}
.sw{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px dashed var(--line)}
.sw:last-child{border-bottom:0}
.sw .t{font-size:12.5px}
.sw .d{font-size:11.5px;color:var(--dim);margin-top:2px;max-width:52ch}
.mini{font-size:11px;color:var(--dim)}
.svcname{min-width:11em}
.acts{display:flex;gap:6px}
.foot{color:var(--dim);font-size:11px;text-align:center;padding:4px 0 10px}
details summary{cursor:pointer;color:var(--dim);font-size:12px;font-weight:600}
</style></head><body>
<h1>kai-mode 控制台 <span class="mini">记忆栈 + llama.cpp</span></h1>
<div class="sub mono" id="sub">连接中…</div>
<div id="banner"></div>
<div id="jobbox"></div>

<div class="card"><h2>一键操作</h2>
  <div class="btnrow">
    <button class="pri" data-a="start-stack">全栈启动</button>
    <button class="dan" data-a="stop-stack">全栈停止</button>
    <button data-a="restart-stack">全栈重启</button>
    <button data-a="wake-embed">立即唤醒嵌入模型</button>
  </div>
  <div class="btnrow">
    <button data-a="open-logs">打开日志目录</button>
    <button data-a="open-models">打开模型目录</button>
    <button id="bAuto">开机自启：—</button>
  </div>
  <div class="note">开机自启会在「启动」文件夹写入 <code>kai-mode-memory.vbs</code>，登录后静默拉起全栈（不弹黑框）。不需要时再点一次即可移除。</div>
</div>

<div class="card"><h2>服务开关</h2><div id="svc"></div>
  <div class="note" style="margin-top:8px">控制台自身 8891 不在此处关闭：本页面就挂在它上面。「停全栈」只停记忆栈四件套（8899/8890/8888/8889），不动 8891 和对话后端 8080。</div>
</div>

<div class="card"><h2>模型开关与休眠</h2>
  <div class="sw"><div><div class="t">当前嵌入模型 <span class="mono mini" id="mdl">—</span></div><div class="d" id="idleline">—</div></div>
    <div class="mini mono" id="idlecount">—</div></div>
  <div class="bar"><i id="idlebar"></i></div>
  <div class="sw"><div><div class="t">选择嵌入模型</div><div class="d">切换会自动重启 8899 与 8890；选择会被记住，休眠后唤醒也用它</div></div>
    <select id="selModel"></select></div>
  <div class="btnrow" style="margin-top:10px">
    <button class="pri" id="bLoad">加载 / 切换该模型</button>
    <button id="bRestart">重启嵌入栈</button>
    <button class="dan" id="bStop">停止嵌入栈</button>
  </div>
  <div class="sw"><div><div class="t">多久没请求就休眠</div><div class="d">无向量请求超过该时长，看门狗卸载 8899 的模型（约省 1 GB 显存），代理 8890 保持在线</div></div>
    <select id="selIdle"></select></div>
  <div class="sw"><div><div class="t">休眠后自动唤醒</div><div class="d">下一个请求到达时由代理拉起后端，首次请求慢 2–5 秒</div></div>
    <button id="bWake">—</button></div>
  <div class="sw"><div><div class="t">多模态投影 (mmproj)</div><div class="d">给嵌入模型挂视觉投影器；纯文本检索用不到它，只是多占显存</div></div>
    <button id="bMm">—</button></div>
</div>

<div class="card"><h2>llama.cpp 对话后端 <span class="mono mini">:8080</span></h2>
  <div class="sw"><div><div class="t">当前对话模型 <span class="mono mini" id="cmdl">—</span></div><div class="d" id="cline">—</div></div>
    <div class="mini mono" id="cjob">—</div></div>
  <div class="sw"><div><div class="t">选择对话模型</div><div class="d">只列 <code>chat</code> 类 GGUF；切换会重启 8080，记忆栈 8899 不受影响</div></div>
    <select id="selChat"></select></div>
  <div class="sw"><div><div class="t">上下文窗口</div><div class="d">对话后端 <code>-c</code>，改后需重启 8080 生效</div></div>
    <select id="selCtx"></select></div>
  <div class="btnrow" style="margin-top:10px">
    <button class="pri" id="bChatStart">启动对话后端</button>
    <button id="bChatRestart">重启对话后端</button>
    <button class="dan" id="bChatStop">停止对话后端</button>
  </div>
  <div class="sw"><div><div class="t">对话多模态投影</div><div class="d">给对话模型挂 mmproj（视觉输入）；只有配套的 mmproj 文件存在时才生效</div></div>
    <button id="bChatMm">—</button></div>
</div>

<div class="card"><details><summary>为什么有两个嵌入模型？</summary>
<div class="note" style="margin-top:8px">
它们不是两个模型，是一套。<b>embeddinggemma-2-Q8_0.gguf</b>（0.29 GB）是嵌入主模型，把文本编码成 768 维向量，代理再按 MRL 截断到 512 维并做 L2 归一化，所以库里所有向量都是 512 维。<br>
<b>mmproj-embeddinggemma-2-Q8_0.gguf</b>（0.52 GB）是同一个模型的多模态投影器，<b>projector</b> 不是 embedding 模型：它只负责把图片映射进同一个向量空间，<b>不能单独承担嵌入任务</b>。<br>
实测结论：单用它当主模型，llama-server 直接报 <code>CLIP cannot be used as main model, use it with --mmproj instead</code>；用 <code>-m embeddinggemma-2-Q8_0.gguf --mmproj mmproj-embeddinggemma-2-Q8_0.gguf</code> 可以正常加载，嵌入仍是 768 维（代理照旧截到 512）。<br>
所以：<b>主模型不能删</b>；<b>mmproj 删了也不影响纯文本检索</b>，只是失去图片进同一向量空间的能力。库里已存的 512 维向量两者都不受影响。
</div></details></div>

<div class="card"><h2>记忆条目</h2><div id="banks" class="note">—</div></div>
<div class="card"><h2>GPU</h2><div id="gpu" class="note">—</div></div>
<div class="card"><h2>日志目录</h2><div class="note mono" id="logs">—</div></div>
<div class="foot mono" id="foot">—</div>
<div id="toast"></div>
<script>
var $=function(i){return document.getElementById(i)}
// This page also runs inside the magpie artifact iframe (origin null), so never use relative URLs.
var API='http://127.0.0.1:8891';
// 写动作令牌由 8891 在服务本页时注入（T9 #40）；iframe 里的静态页拿不到，写动作一律被拒。
var TOKEN=__KAI_CONSOLE_TOKEN_JSON__;
var busy=false,cfg={idle_minutes:30,auto_wake:true,load_mmproj:false},loadedOnce=false,curBuild=null,blockedKey=null,lastChatCfg={};
function toast(t){var e=$('toast');e.textContent=t;e.classList.add('show');clearTimeout(e._t);e._t=setTimeout(function(){e.classList.remove('show')},3200)}
function lock(v){busy=v;document.querySelectorAll('button').forEach(function(b){b.disabled=v})}
async function act(action,extra,forceable){
  if(busy)return;
  var opt=extra||{},ok2=true;
  if(forceable){
    if(blockedKey===action){opt.force=true;blockedKey=null}
    else{blockedKey=null}
  }
  lock(true);toast('执行中…');
  try{
    var body=Object.assign({action:action},opt);
    var r=await fetch(API+'/api/action',{method:'POST',headers:{'Content-Type':'application/json','X-Kai-Token':TOKEN},body:JSON.stringify(body)});
    var d=await r.json();
    var msg=(d.messages||[]).join(' / ');
    if(!d.ok&&forceable&&msg.indexOf('再点一次')>=0)blockedKey=action;
    toast((d.ok?'✓ ':'! ')+msg);
  }catch(e){toast('请求失败: '+e.message)}
  lock(false);setTimeout(refresh,600);
}
function fmt(sec){if(sec==null)return '—';var m=Math.floor(sec/60);return m<1?Math.round(sec)+' 秒':(m+' 分钟')}
function svcButtons(key){
  if(key==='console')return '<span class="mini">本页面</span>';
  var map={embed:['start-backend','stop-backend'],proxy:['start-proxy','stop-proxy'],api:['start-api','stop-api'],ui:['start-ui','stop-ui'],chat:['start-chat','stop-chat']};
  var m=map[key];if(!m)return '';
  return '<div class="acts"><button class="sm" data-a="'+m[0]+'">启动</button><button class="sm dan" data-a="'+m[1]+'">停止</button></div>';
}
function bind(){document.querySelectorAll('button[data-a]').forEach(function(b){if(b._b)return;b._b=1;b.addEventListener('click',function(){
  // confirm() is a no-op inside the sandboxed magpie artifact iframe, so use a 2-step arm instead
  if(b.getAttribute('data-a')==='stop-stack'&&!b._arm){
    b._orig=b.textContent;b.textContent='再点一次确认停止';
    b._arm=setTimeout(function(){b._arm=null;b.textContent=b._orig},4000);return;
  }
  if(b._arm){clearTimeout(b._arm);b._arm=null;b.textContent=b._orig}
  act(b.getAttribute('data-a'));
})})}
async function loadBanks(){
  var el=$('banks');if(!el)return;
  try{
    var r=await fetch(API+'/api/banks',{cache:'no-store'});var d=await r.json();
    if(d.ok&&d.count!=null)el.textContent='bank '+d.count+' 个（8888 /v1/default/banks 代理）';
    else el.textContent='8888 banks 未就绪：'+(d.error||'未知原因');
  }catch(e){el.textContent='8888 banks 读不到：'+e.message}
}
async function refresh(){
  var d;
  try{
    var r=await fetch(API+'/api/status',{cache:'no-store'});d=await r.json();
  }catch(e){
    $('banner').style.display='block';
    $('banner').textContent='控制台 (8891) 无响应 —— 记忆控制台服务可能已停止。可以运行 start-memory.ps1 重新拉起，或重开本页。';
    $('svc').innerHTML='<div class="note">离线</div>';return;
  }
  $('banner').style.display='none';
  var j=d.job||{},jb=$('jobbox');
  if(j.msgs&&j.msgs.length){
    jb.style.display='block';jb.className=j.running?'':'off';
    var secs=j.running?Math.max(0,Math.round(Date.now()/1000-j.since)):(j.elapsed==null?0:j.elapsed);
    jb.innerHTML='<div class="jl"><span class="jt">'+(j.running?'进行中：':'已完成：')+(j.label||'')+'</span>'
      +'<span class="mini mono">'+(j.running?('已用 '+secs+' 秒'):('用时 '+secs+' 秒'))+'</span></div>'
      +'<div class="bar"><i class="'+(j.running?'run':'ok')+'" style="width:100%"></i></div>'
      +j.msgs.map(function(m){return '<div class="m">· '+m+'</div>'}).join('');
  }else{jb.style.display='none'}
  if(curBuild===null)curBuild=d.build;
  else if(d.build&&d.build!==curBuild){ // code changed on disk: pull the new markup in
    $('sub').textContent='检测到控制台代码已更新，正在重新加载…';
    curBuild=d.build;setTimeout(function(){location.reload()},900);return;
  }
  $('sub').textContent='更新于 '+new Date().toLocaleTimeString()+'　控制台 8891　build '+d.build;
  var h='';
  (d.services||[]).forEach(function(s){
    h+='<div class="row"><div><span class="dot '+(s.up?'on':'')+'"></span><span class="svcname">'+s.name+'</span> <span class="mono mini">:'+s.port+'</span> <span class="mono mini">'+(s.up?('pid '+s.pid):'未运行')+'</span></div>'+svcButtons(s.key)+'</div>';
  });
  $('svc').innerHTML=h;bind();
  var idle=d.idle||{};
  cfg={idle_minutes:idle.minutes,auto_wake:idle.auto_wake,load_mmproj:idle.load_mmproj,active_model:idle.active_model};
  var _am=d.active_embed_model;
  var actv=(_am&&typeof _am==='object')?(_am.file||_am.path||''):(_am||'');
  var picked=actv?actv.split(/[\\/]/).pop():(idle.active_model||'');
  $('mdl').textContent=picked?(picked+(actv?'':'（已休眠，待唤醒）')):'（未加载）';
  var s1=idle.minutes?('策略：'+idle.minutes+' 分钟无请求后休眠'):'策略：不自动休眠';
  if(idle.asleep)s1+='　· 模型已休眠，下个请求自动唤醒';
  if(idle.waking)s1+='　· 正在唤醒…';
  s1+=(idle.auto_wake?'　· 自动唤醒开':'　· 自动唤醒关');
  if(idle.inflight)s1+='　· 进行中 '+idle.inflight+' 个请求';
  $('idleline').textContent=s1;
  $('idlecount').textContent=(idle.idle_sec==null?'代理未上报':('已空闲 '+fmt(idle.idle_sec)))+((idle.requests!=null)?('　共 '+idle.requests+' 次请求'):'');
  var pct=0;
  if(idle.limit_sec&&idle.idle_sec!=null)pct=Math.min(100,Math.round(idle.idle_sec/idle.limit_sec*100));
  var bar=$('idlebar');bar.style.width=pct+'%';bar.className=pct>70?'':'ok';
  if(!loadedOnce){
    var box=$('selIdle');
    [[0,'不自动休眠'],[10,'10 分钟'],[15,'15 分钟'],[30,'30 分钟'],[60,'1 小时'],[120,'2 小时'],[240,'4 小时']].forEach(function(o){
      var op=document.createElement('option');op.value=o[0];op.textContent=o[1];box.appendChild(op);
    });
    $('selIdle').addEventListener('change',function(){act('settings',{options:{idle_minutes:parseInt(this.value,10)}})});
    $('bWake').addEventListener('click',function(){act('settings',{options:{auto_wake:!cfg.auto_wake}})});
    $('bMm').addEventListener('click',function(){act('settings',{options:{load_mmproj:!cfg.load_mmproj}})});
    $('bLoad').addEventListener('click',function(){act('set-model',{model:$('selModel').value},true)});
    $('bRestart').addEventListener('click',function(){act('restart-embed',{model:$('selModel').value},true)});
    $('bStop').addEventListener('click',function(){
      if(!this._arm){this._orig=this.textContent;this.textContent='再点一次确认停止';
        this._arm=setTimeout(function(){$('bStop')._arm=null;$('bStop').textContent=$('bStop')._orig},4000);return}
      clearTimeout(this._arm);this._arm=null;this.textContent=this._orig;act('stop-embed');});
    $('bChatStart').addEventListener('click',function(){act('start-chat',{model:$('selChat').value})});
    $('bChatRestart').addEventListener('click',function(){act('restart-chat',{model:$('selChat').value})});
    $('bChatStop').addEventListener('click',function(){
      if(!this._arm){this._orig=this.textContent;this.textContent='再点一次确认停止';
        this._arm=setTimeout(function(){$('bChatStop')._arm=null;$('bChatStop').textContent=$('bChatStop')._orig},4000);return}
      clearTimeout(this._arm);this._arm=null;this.textContent=this._orig;act('stop-chat');});
    $('bChatMm').addEventListener('click',function(){act('chat-settings',{options:{chat_mmproj:!(lastChatCfg.mmproj||false)}})});
    $('selChat').addEventListener('change',function(){act('set-chat-model',{model:this.value})});
    var cb=$('selCtx');
    [[4096,'4096'],[8192,'8192'],[16384,'16384'],[32768,'32768'],[65536,'65536']].forEach(function(o){
      var op=document.createElement('option');op.value=o[0];op.textContent=o[1];cb.appendChild(op);
    });
    cb.addEventListener('change',function(){act('chat-settings',{options:{chat_ctx:parseInt(this.value,10)}})});
  }
  $('selIdle').value=String(idle.minutes==null?30:idle.minutes);
  $('bWake').textContent=idle.auto_wake?'已开启':'已关闭';
  $('bMm').textContent=idle.load_mmproj?'加载中':'不加载';
  // ---- llama.cpp 对话后端 (8080)
  var cc=d.chat_cfg||{},cn=d.chat_model,cp=d.chat_port||8080,cj=d.chat_job||{};
  lastChatCfg=cc;
  if(cn&&cn.file){$('cmdl').textContent=cn.file}
  else{$('cmdl').textContent=(cc.model||cc.default||'（未启动）')+(cc.model||cc.default?'（待启动）':'')}
  var cs=cn&&cn.file?('运行中 · 上下文 '+cn.ctx+' · 端口 '+cp):('未运行 · 启动用 '+cp+' 端口；选定的对话模型 '+(cc.model||cc.default||'无'));
  if(cj.running)cs='启动中（已 '+Math.round(cj.elapsed||0)+' 秒）… 大模型加载可能 20~120 秒';
  else if(cj.last)cs+='　· 上次：'+cj.last;
  $('cline').textContent=cs;
  $('cjob').textContent=cj.running?'加载中':'';
  $('bChatMm').textContent=cc.mmproj?'开':'关';
  if($('selCtx').options.length)$('selCtx').value=String(cc.ctx||16384);
  if(cc.model&&$('selChat').value!==cc.model&&!cj.running){
    var found=false;
    Array.prototype.forEach.call($('selChat').options,function(o){if(o.value===cc.model)found=true});
    if(found)$('selChat').value=cc.model;
  }
  if(!$('selChat').value&&cc.default&&!cj.running)$('selChat').value=cc.default;
  if(!$('bAuto')._arm)$('bAuto').textContent='开机自启：'+(d.autostart?'已开启':'未开启');
  var g=d.gpu;
  $('gpu').textContent=g?(g.name+'　显存 '+g.used_mb+' / '+g.total_mb+' MB ('+g.pct+'%)　负载 '+g.util_pct+'%'):'未读到 nvidia-smi';
  $('logs').textContent=d.logs||'—';
  loadBanks();
  if(!loadedOnce){
    try{
      var r2=await fetch(API+'/api/models',{cache:'no-store'});var m=await r2.json();
      var sel=$('selModel');sel.innerHTML='';
      (m.models||[]).filter(function(x){return x.kind==='embed'}).forEach(function(x){
        var op=document.createElement('option');op.value=x.file;op.textContent=x.file+'  ('+x.size_gb+' GB)';sel.appendChild(op);
      });
      if(idle.active_model)sel.value=idle.active_model;
      var selc=$('selChat');selc.innerHTML='';
      (m.models||[]).filter(function(x){return x.kind==='chat'}).forEach(function(x){
        var op=document.createElement('option');op.value=x.file;op.textContent=x.file+'  ('+x.size_gb+' GB)';selc.appendChild(op);
      });
      (m.models||[]).filter(function(x){return x.kind==='projector'}).forEach(function(x){
        var op=document.createElement('option');op.disabled=true;
        op.value='';op.textContent=x.file+' (投影器，不可作主模型)';selc.appendChild(op);
      });
    }catch(e){}
    loadedOnce=true;
  }
  $('foot').textContent='kai-mode 控制台（记忆栈 + llama.cpp） · build '+d.build+' · 改完 memory_console.py 重启控制台后本页会自动刷新';
}
$('bAuto').addEventListener('click',function(){
  if(this._arm){clearTimeout(this._arm);this._arm=null;var on=/开启/.test(this._text||'');
    this.textContent=this._orig;act('autostart',{options:{on:on}});return}
  var on=!/已开启/.test($('bAuto').textContent);
  if(!on){act('autostart',{options:{on:false}});return}
  this._orig=$('bAuto').textContent;this._text='开启';
  this.textContent='再点一次确认开启（登录后静默拉起全栈）';
  this._arm=setTimeout(function(){$('bAuto')._arm=null;$('bAuto').textContent=$('bAuto')._orig},4000);
});
bind();refresh();setInterval(refresh,3000);
</script></body></html>
"""


def page_html():
    """把写动作令牌注入页面。令牌只出现在本机同源响应里：HTML 响应不外发 CORS，sandbox iframe 读不到。"""
    return PAGE.replace("__KAI_CONSOLE_TOKEN_JSON__", json.dumps(console_token()))


class Handler(BaseHTTPRequestHandler):
    server_version = "kai-console/1.0"

    def log_message(self, fmt, *args):  # silence request log
        return

    def _cors(self, same_origin_only=False):
        """Reflect only the origins we actually serve: our own page, and `null` from the
        sandboxed magpie artifact iframe. Anything else gets no CORS headers at all.

        same_origin_only: HTML 页面走这条。页面里带着写动作令牌，所以只反射本机同源 origin，
        永不反射 iframe 的 `null`，也不认 KAI_CONSOLE_ALLOWED_ORIGINS 的通配。
        """
        origin = self.headers.get("Origin")
        allow = None
        if same_origin_only:
            own = (
                "http://127.0.0.1:%d" % CONSOLE_PORT,
                "http://localhost:%d" % CONSOLE_PORT,
            )
            if origin and origin in own:
                allow = origin
        elif ALLOW_ANY:
            allow = origin or "*"
        elif origin and origin in _ALLOWED:
            allow = origin
        if allow:
            self.send_header("Access-Control-Allow-Origin", allow)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kai-Token")
            self.send_header("Access-Control-Max-Age", "600")
            # Chrome's Private Network Access: a public page reaching 127.0.0.1 asks for this.
            self.send_header("Access-Control-Allow-Private-Network", "true")
        return allow

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self._cors(ctype.startswith("text/html"))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionAbortedError):
            pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self._cors()
        self.end_headers()

    def _banks_payload(self):
        """代理 8888 /v1/default/banks：页面只读 bank 条数，不直连 8888（跨端口、无 CORS）。"""
        url = "http://127.0.0.1:%d/v1/default/banks" % API_PORT
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:
                payload = json.loads(resp.read().decode("utf-8", "replace") or "{}")
        except Exception as exc:  # noqa: BLE001
            return 502, json.dumps(
                {"ok": False, "count": None, "error": "8888 /v1/default/banks 不可用：%s" % exc},
                ensure_ascii=False,
            )
        items = payload.get("banks") if isinstance(payload, dict) else payload
        if items is None and isinstance(payload, dict):
            items = payload.get("items")
        count = len(items) if isinstance(items, list) else None
        return 200, json.dumps({"ok": True, "count": count, "banks": items}, ensure_ascii=False)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, page_html(), "text/html; charset=utf-8")
        elif path == "/api/banks":
            self._send(*self._banks_payload())
        elif path == "/api/status":
            try:
                self._send(200, json.dumps(status(), ensure_ascii=False))
            except Exception as exc:  # noqa: BLE001
                self._send(500, json.dumps({"error": str(exc)}, ensure_ascii=False))
        elif path == "/api/models":
            active = backend_props()
            self._send(
                200,
                json.dumps({"models": list_models(), "active": active}, ensure_ascii=False),
            )
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path.split("?")[0] != "/api/action":
            self._send(404, json.dumps({"error": "not found"}))
            return
        token = console_token()
        if not token:
            self._send(
                503,
                json.dumps(
                    {
                        "ok": False,
                        "messages": ["写动作令牌不可用（%s 读写失败），已拒绝" % CONSOLE_TOKEN_FILE],
                    },
                    ensure_ascii=False,
                ),
            )
            return
        given = (self.headers.get("X-Kai-Token") or "").strip()
        if not (given and secrets.compare_digest(given, token)):
            self._send(
                401,
                json.dumps(
                    {
                        "ok": False,
                        "messages": [
                            "缺少或错误的 X-Kai-Token（令牌见 %s）" % CONSOLE_TOKEN_FILE
                        ],
                    },
                    ensure_ascii=False,
                ),
            )
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            ok, messages = do_action(
                payload.get("action", ""), payload.get("model"), payload.get("options")
            )
            self._send(
                200,
                json.dumps({"ok": bool(ok), "messages": messages}, ensure_ascii=False),
            )
        except Exception as exc:  # noqa: BLE001
            self._send(500, json.dumps({"ok": False, "messages": [str(exc)]}, ensure_ascii=False))


def main():
    threading.Thread(target=_idle_watchdog, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", CONSOLE_PORT), Handler)
    srv.daemon_threads = True
    try:  # pythonw.exe has no stdout; an unguarded print would kill the server pre-serve
        print("kai-mode memory console on http://127.0.0.1:%d" % CONSOLE_PORT, flush=True)
    except Exception:  # noqa: BLE001
        pass
    srv.serve_forever()


if __name__ == "__main__":
    main()
