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

HINDSIGHT_DIR = os.environ.get(
    "KAI_HINDSIGHT_DIR", r"D:\kaikaikid\tools\kai-mode\engine\memory\hindsight"
)
PROXY_PY = os.path.join(HINDSIGHT_DIR, "llama_embed_proxy.py")
START_PS1 = os.path.join(HINDSIGHT_DIR, "start-memory.ps1")
LOG_DIR = r"D:\kaikaikid\data\kai-mode\memory\logs"

# System interpreter, deliberately NOT resolved through PATH: on this box `python` points at
# the Marvis runtime (python311). pythonw.exe keeps the child window-less.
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

    active = backend_props()
    return {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "services": services,
        "health": health,
        "gpu": gpu_info(),
        "active_embed_model": active,
        "proxy_dim": (health.get("proxy") or {}).get("dim"),
        "interpreter": EMBED_PY,
        "logs": LOG_DIR,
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
    mmproj = _find_mmproj(_basename(model_path))
    if mmproj:
        args[2:2] = ["--mmproj", mmproj]
    if not os.path.isfile(LLAMA_EXE):
        return False, "找不到 llama-server.exe: %s" % LLAMA_EXE
    _spawn(args, LLAMA_DIR, "llama-embed")
    for _ in range(240):
        if port_open(EMBED_PORT):
            return True, "嵌入后端已启动 (%s)" % _basename(model_path)
        time.sleep(0.5)
    return False, "启动超时，见 %s\\llama-embed.err.log" % LOG_DIR


def _default_embed_model():
    for m in list_models():
        if m["kind"] == "embed":
            return m["file"]
    return None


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


def do_action(action: str, model: str | None):
    if action == "start-embed":
        ok1, m1 = start_embed_backend(model)
        ok2, m2 = start_proxy()
        return ok1 or ok2, [m1, m2]
    if action == "stop-embed":
        a = stop_port(PROXY_PORT)
        b = stop_port(EMBED_PORT)
        return (a or b), ["代理已停止" if a else "代理本就未运行", "后端已停止" if b else "后端本就未运行"]
    if action == "restart-embed":
        stop_port(PROXY_PORT)
        stop_port(EMBED_PORT)
        time.sleep(0.6)
        ok1, m1 = start_embed_backend(model)
        ok2, m2 = start_proxy()
        return ok1 and ok2, [m1, m2]
    if action == "set-model":
        if not model:
            return False, ["未指定模型"]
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
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>kai-mode 记忆控制台</title>
<style>
:root{--bg:#0f1115;--card:#171a21;--line:#252a34;--fg:#e6e9ef;--dim:#8b93a4;
--ok:#3ddc97;--bad:#ff6b6b;--warn:#ffb454;--acc:#5b9dff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
font:13px/1.5 "Segoe UI","Microsoft YaHei",system-ui,sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:22px 18px 40px}
header{display:flex;align-items:baseline;gap:12px;margin-bottom:16px;flex-wrap:wrap}
h1{font-size:16px;margin:0;font-weight:600;letter-spacing:.3px}
.sub{color:var(--dim);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(268px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
.card h2{font-size:11px;margin:0 0 10px;color:var(--dim);font-weight:600;
letter-spacing:.9px;text-transform:uppercase}
.svc{display:flex;align-items:center;gap:9px;padding:5px 0;border-bottom:1px dashed #20252e}
.svc:last-child{border:0}
.dot{width:7px;height:7px;border-radius:50%;flex:0 0 auto;background:var(--bad)}
.dot.on{background:var(--ok);box-shadow:0 0 8px rgba(61,220,151,.55)}
.svc .nm{flex:1}
.svc .pt{color:var(--dim);font-size:11px;font-variant-numeric:tabular-nums}
.svc .pid{color:#5c6474;font-size:11px;min-width:52px;text-align:right;
font-variant-numeric:tabular-nums}
.mut{color:var(--dim)}
.bar{height:6px;background:#20252e;border-radius:3px;overflow:hidden;margin:9px 0 6px}
.bar i{display:block;height:100%;background:linear-gradient(90deg,var(--acc),var(--ok))}
.row{display:flex;justify-content:space-between;gap:10px;padding:3px 0}
.k{color:var(--dim)}
.v{font-variant-numeric:tabular-nums;text-align:right;word-break:break-all}
button{background:#222836;color:var(--fg);border:1px solid var(--line);border-radius:7px;
padding:6px 11px;font-size:12px;cursor:pointer;font-family:inherit}
button:hover{border-color:var(--acc);color:#fff}
button:disabled{opacity:.4;cursor:not-allowed}
button.p{background:var(--acc);border-color:var(--acc);color:#08111f;font-weight:600}
button.d{border-color:#4a2b2b;color:#ff9b9b}
.btns{display:flex;gap:7px;flex-wrap:wrap;margin-top:11px}
table{width:100%;border-collapse:collapse;font-size:12px}
th{text-align:left;color:var(--dim);font-weight:500;font-size:11px;padding:5px 6px;
border-bottom:1px solid var(--line)}
td{padding:6px;border-bottom:1px solid #1d222b;vertical-align:middle}
tr:last-child td{border:0}
tr.act td{background:#1b2733}
.tag{font-size:10px;padding:1px 6px;border-radius:9px;border:1px solid var(--line);color:var(--dim)}
.tag.on{color:var(--ok);border-color:#245c44}
.toast{position:fixed;right:18px;bottom:18px;max-width:420px;background:#1b2130;
border:1px solid var(--line);border-radius:9px;padding:11px 14px;font-size:12px;
opacity:0;transform:translateY(8px);transition:.22s;pointer-events:none}
.toast.show{opacity:1;transform:none}
.mono{font-family:Consolas,monospace;font-size:11px}
</style></head><body><div class="wrap">
<header><h1>kai-mode 记忆控制台</h1>
<span class="sub" id="ts">加载中…</span>
<span class="sub" id="dim"></span></header>
<div class="grid">
  <div class="card"><h2>服务</h2><div id="svcs"></div></div>
  <div class="card"><h2>GPU</h2><div id="gpu">…</div></div>
  <div class="card"><h2>嵌入式模型</h2><div id="model">…</div>
    <div class="btns">
      <button class="p" id="bStart">启动嵌入栈</button>
      <button id="bRestart">重启</button>
      <button class="d" id="bStop">停止</button>
    </div>
  </div>
</div>
<div class="card" style="margin-top:12px"><h2>模型清单</h2>
<table><thead><tr><th>文件</th><th>类型</th><th>体积</th><th style="width:96px"></th></tr></thead>
<tbody id="models"></tbody></table>
<div class="sub" style="margin-top:9px">切换只影响嵌入后端（8899）；对话模型 8080 由 start-chat.bat 单独管理。</div>
</div>
<div class="card" style="margin-top:12px"><h2>记忆服务 (8888 / 8889)</h2>
<div class="btns" style="margin:0">
  <button id="bMemStart">启动记忆服务</button>
  <button class="d" id="bMemStop">停止记忆服务</button>
  <button id="bLogs">日志目录</button>
</div></div>
</div><div class="toast" id="toast"></div>
<script>
var busy=false;
function el(id){return document.getElementById(id)}
function toast(msg){var t=el('toast');t.textContent=msg;t.className='toast show';
clearTimeout(t._h);t._h=setTimeout(function(){t.className='toast'},4200)}
function esc(s){return String(s==null?'':s).replace(/[<>&]/g,function(c){
return {'<':'&lt;','>':'&gt;','&':'&amp;'}[c]})}
function render(st){
  window._LOG=st.logs;
  el('ts').textContent='更新于 '+st.ts;
  el('dim').textContent=st.proxy_dim?('出口维度 '+st.proxy_dim):'';
  el('svcs').innerHTML=st.services.map(function(s){
    return '<div class="svc"><span class="dot '+(s.up?'on':'')+'"></span>'+
      '<span class="nm">'+esc(s.name)+'<div class="mut" style="font-size:11px">'+esc(s.hint)+'</div></span>'+
      '<span class="pt">:'+s.port+'</span><span class="pid">'+(s.pid||'—')+'</span></div>'}).join('');
  var g=st.gpu;
  el('gpu').innerHTML=g?('<div class="row"><span class="k">型号</span><span class="v">'+esc(g.name)+'</span></div>'+
    '<div class="bar"><i style="width:'+g.pct+'%"></i></div>'+
    '<div class="row"><span class="k">显存</span><span class="v">'+g.used_mb+' / '+g.total_mb+' MB ('+g.pct+'%)</span></div>'+
    '<div class="row"><span class="k">利用率</span><span class="v">'+g.util_pct+'%</span></div>')
    :'<span class="mut">nvidia-smi 不可用</span>';
  var am=st.active_embed_model;
  el('model').innerHTML='<div class="row"><span class="k">当前加载</span><span class="v">'+
    (am?esc(am.file):'<span class="mut">未运行</span>')+'</div>'+
    '<div class="row"><span class="k">解释器</span><span class="v mono">'+esc(st.interpreter)+'</span></div>'+
    '<div class="row"><span class="k">日志</span><span class="v mono">'+esc(st.logs)+'</span></div>';
}
function renderModels(ms,active){
  el('models').innerHTML=ms.map(function(m){
    var on=active&&active.file===m.file;
    return '<tr class="'+(on?'act':'')+'"><td class="mono">'+esc(m.file)+'</td>'+
      '<td><span class="tag '+(on?'on':'')+'">'+({'embed':'嵌入','chat':'对话','projector':'投影器'}[m.kind]||m.kind)+(on?' · 使用中':'')+'</span></td>'+
      '<td class="mut">'+m.size_gb+' GB</td><td style="text-align:right">'+
      (m.kind==='embed'&&!on?'<button onclick="useModel(\\''+esc(m.file)+'\\')">切换</button>':'')+
      '</td></tr>'}).join('');
}
function load(){
  fetch('/api/status').then(function(r){return r.json()}).then(render).catch(function(){});
  fetch('/api/models').then(function(r){return r.json()}).then(function(d){
    renderModels(d.models, d.active)}).catch(function(){});
}
function act(body,label){
  if(busy)return;busy=true;toast(label+'…');
  fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(body)}).then(function(r){return r.json()}).then(function(d){
    toast((d.ok?'✔ ':'✖ ')+(d.messages||[]).join('；'));
    busy=false;setTimeout(load,400)}).catch(function(e){toast('请求失败: '+e);busy=false});
}
function useModel(f){if(confirm('切换到 '+f+' 并重启嵌入后端？'))act({action:'set-model',model:f},'切换模型')}
el('bStart').onclick=function(){act({action:'start-embed'},'启动嵌入栈')};
el('bRestart').onclick=function(){act({action:'restart-embed'},'重启嵌入栈')};
el('bStop').onclick=function(){if(confirm('停止嵌入后端与代理？记忆检索会中断。'))act({action:'stop-embed'},'停止嵌入栈')};
el('bMemStart').onclick=function(){act({action:'memory-start'},'启动记忆服务')};
el('bMemStop').onclick=function(){if(confirm('停止记忆服务（含嵌入栈）？'))act({action:'memory-stop'},'停止记忆服务')};
el('bLogs').onclick=function(){alert('日志目录：\n'+(window._LOG||''))};
load();setInterval(load,3000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "kai-console/1.0"

    def log_message(self, fmt, *args):  # silence request log
        return

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionAbortedError):
            pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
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
        try:
            length = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            ok, messages = do_action(payload.get("action", ""), payload.get("model"))
            self._send(
                200,
                json.dumps({"ok": bool(ok), "messages": messages}, ensure_ascii=False),
            )
        except Exception as exc:  # noqa: BLE001
            self._send(500, json.dumps({"ok": False, "messages": [str(exc)]}, ensure_ascii=False))


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", CONSOLE_PORT), Handler)
    srv.daemon_threads = True
    try:  # pythonw.exe has no stdout; an unguarded print would kill the server pre-serve
        print("kai-mode memory console on http://127.0.0.1:%d" % CONSOLE_PORT, flush=True)
    except Exception:  # noqa: BLE001
        pass
    srv.serve_forever()


if __name__ == "__main__":
    main()
