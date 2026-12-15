#!/usr/bin/env python3
"""中控台只读聚合服务（127.0.0.1:8892）。

唯一数据地址：手册 / 看板 / 记忆 / 体检 四张面都从这里取数，页面不再各自去翻文件、
各自去探端口。

为什么是零写端点：这台服务只负责「读出来给页面看」。任何会改仓、改数据、改配置的动作
都不进这里——写动作要么留在各自的 CLI，要么在 #40/T9 里单独用令牌授权另开面。
因此本文件不实现任何写方法，只有 GET 与 OPTIONS；
`tests/test_console_service.py` 会 grep 本文件确认没有 do_POST / do_PUT / do_DELETE。

CORS：只认三个来源——artifact 外壳页的 null、magpie artifact 宿主 127.0.0.1:3425、
以及本服务自己。别的一律不给跨域头。不做反向代理：3425 是 artifact 宿主，
不拿它当转发层（ADR-0057 D3-4）。

用法：
    python engine/console/server.py                 # 就地跑（不走守护进程）
    python engine/console/server.py --ensure        # 端口活着就退出 0（自启动件反复调用不叠加）
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sources  # noqa: E402

HOST = "127.0.0.1"
PORT = 8892
WATCHDOG_LOCK_PORT = 8893  # 看门狗单实例锁：本机只有一把，抢不到就退
CONSOLE_TTL = 2.0  # 实时页构建结果复用窗口，挡住连点造成的重复构建

_BOARDFEED = None
_CONSOLE_CACHE = {"at": 0.0, "html": ""}


def _load(path, name):
    """按文件路径加载仓内模块：构建通道与数据通道各处一份实现，服务里不重写。"""
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("加载失败：%s" % path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _boardfeed(root):
    """看板数据通道（console/boardfeed.py）：票从 board.db 全量取，一处实现。"""
    global _BOARDFEED
    if _BOARDFEED is None:
        path = os.path.join(root, "console", "boardfeed.py")
        if not os.path.exists(path):
            raise RuntimeError("看板数据通道不在：console/boardfeed.py")
        _BOARDFEED = _load(path, "kb_boardfeed")
    return _BOARDFEED


def _console_html(root):
    """实时页：每次请求按仓内现状重构建，刷新后就能看到新读数（不再靠重发产物）。"""
    now = time.time()
    if _CONSOLE_CACHE["html"] and now - _CONSOLE_CACHE["at"] < CONSOLE_TTL:
        return _CONSOLE_CACHE["html"]
    path = os.path.join(root, "scripts", "build_console.py")
    if not os.path.exists(path):
        raise RuntimeError("构建入口不在：scripts/build_console.py")
    mod = _load(path, "kb_build_console")
    html = mod.render(root)
    _CONSOLE_CACHE.update({"at": now, "html": html})
    return html


ALLOWED_ORIGINS = frozenset({
    "null",
    "http://127.0.0.1:3425",
    "http://127.0.0.1:8892",
})


class Handler(BaseHTTPRequestHandler):
    """只读路由：/api/overview、/api/doctor、/health。"""

    repo_root = ""
    server_version = "kai-console/1.0"
    sys_version = ""

    # ── 工具 ──────────────────────────────────────────────────────────
    def _origin(self) -> str:
        return (self.headers.get("Origin") or "").strip()

    def _cors(self) -> bool:
        origin = self._origin()
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            return True
        return False

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, code: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _restart(self, delay: float = 0.8) -> None:
        """手动重启：先回话，再另起一个 detached 进程接端口，旧进程硬退出。

        只换这个服务的进程，不动仓内任何文件，也不碰别的端口上的服务。
        """
        args = [sys.executable, os.path.abspath(__file__),
                "--repo-root", self.repo_root, "--quiet", "--replace"]
        flags = 0
        if os.name == "nt":
            flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

        def hop():
            time.sleep(delay)
            try:
                subprocess.Popen(args, cwd=self.repo_root, creationflags=flags,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, close_fds=True)
            finally:
                os._exit(0)

        self._send(200, {"ok": True, "restart": "scheduled",
                         "detail": "旧进程 %.1f 秒后退出，新进程接着占 8892；页面自己重连即可" % delay})
        threading.Thread(target=hop, daemon=True).start()

    def log_message(self, fmt, *args):  # noqa: A003
        if not getattr(self.server, "quiet", False):  # type: ignore[attr-defined]
            sys.stderr.write("[console-8892] %s - %s\n" % (self.address_string(), fmt % args))

    # ── 路由 ──────────────────────────────────────────────────────────
    def do_OPTIONS(self):  # noqa: N802
        if self._origin() not in ALLOWED_ORIGINS:
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self._origin())
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Vary", "Origin")
        self.end_headers()

    def do_GET(self):  # noqa: N802
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        try:
            if path in ("/api/overview", "/api/overview/index.json"):
                self._send(200, sources.overview(self.repo_root))
            elif path == "/api/doctor":
                force = "refresh=1" in self.path
                payload = sources.doctor_report(self.repo_root, force=force)
                checks = payload.get("checks") or []
                if not checks and payload.get("error"):
                    self._send(503, {"ok": False, "error": payload["error"],
                                     "checked_at": payload.get("checked_at")})
                    return
                self._send(200, {
                    "ok": bool(payload.get("ok")),
                    "rc": payload.get("rc"),
                    "checked_at": payload.get("checked_at"),
                    "cached": payload.get("cached"),
                    "cache_age_seconds": payload.get("cache_age_seconds"),
                    "ttl_seconds": payload.get("ttl_seconds"),
                    "run_seconds": payload.get("run_seconds"),
                    "total": len(checks),
                    "groups": sources.group_checks(payload),
                })
            elif path == "/api/refresh":
                # 按需刷新看板（#41/T10）。GET 而非 POST：这个服务一个写方法都不设，
                # 刷新是「把仓外数据重新采集一遍」，不改仓内文件，动作幂等且 60 秒限流。
                board = "kai-mode"
                for part in self.path.split("?", 1)[-1].split("&"):
                    if part.startswith("board="):
                        board = part.split("=", 1)[1] or board
                force = "force=1" in self.path
                result = sources.refresh_board(self.repo_root, board=board, force=force)
                code = 200 if result.get("ok") or result.get("refreshed") is False else 502
                self._send(code, result)
            elif path == "/api/board":
                # 看板快照：票从正本 board.db 全量取（一处实现见 console/boardfeed.py）
                snap, why = _boardfeed(self.repo_root).read_board(self.repo_root)
                if snap is None:
                    self._send(503, {"ok": False, "error": why})
                    return
                self._send(200, {"ok": True, "snapshot": snap})
            elif path in ("/console", "/console.html", "/", "/index.html"):
                # 实时页：按仓内现状现构建，替代原来只认 3425 宿主那一条链
                self._send_html(200, _console_html(self.repo_root))
            elif path == "/api/restart":
                # 页面内手动重启（用户要求）：只换本服务进程，不改仓
                self._restart()
            elif path == "/health":
                self._send(200, {"ok": True, "service": "kai-console", "port": PORT})
            else:
                self._send(404, {"ok": False, "error": "没有这个端点：%s" % path})
        except Exception as exc:  # 服务活着、这个请求炸了：回错误 JSON，不吞掉
            self._send(500, {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)})


def port_alive(port: int, host: str = HOST, timeout: float = 0.5) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _spawn(args, root):
    flags = 0
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200
    try:
        subprocess.Popen([sys.executable, os.path.abspath(__file__)] + args, cwd=root,
                         creationflags=flags, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        return True
    except Exception:
        return False


def watchdog(host: str, port: int, root: str, interval: float = 20.0) -> int:
    """保底：服务掉了就拉起来。单实例靠绑死一个本地锁口，抢不到锁的那个直接退。"""
    lock = socket.socket()
    try:
        lock.bind((host, WATCHDOG_LOCK_PORT))
        lock.listen(1)
    except OSError:
        lock.close()
        return 0
    try:
        while True:
            time.sleep(interval)
            if not port_alive(port, host):
                _spawn(["--repo-root", root, "--ensure", "--quiet"], root)
    finally:
        lock.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="kai-mode 中控台只读聚合服务（8892）")
    ap.add_argument("--host", default=HOST)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--repo-root", default="", help="仓根（默认按本文件上溯两级）")
    ap.add_argument("--ensure", action="store_true", help="端口已存活则直接退出 0")
    ap.add_argument("--replace", action="store_true", help="手动重启用：先等旧进程让出端口再起")
    ap.add_argument("--watchdog", action="store_true", help="只跑看门狗，不提供页面")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    root = os.path.abspath(a.repo_root) if a.repo_root else sources.repo_root()
    if not os.path.isdir(root):
        print("[console-8892] 仓根不存在：%s" % root, file=sys.stderr)
        return 2
    if a.watchdog:
        return watchdog(a.host, a.port, root)
    if a.replace:
        for _ in range(60):  # 最多等 15 秒，让旧进程退干净
            if not port_alive(a.port, a.host):
                break
            time.sleep(0.25)
    if a.ensure and port_alive(a.port, a.host):
        if not a.quiet:
            print("[console-8892] 端口 %d 已存活，跳过启动" % a.port)
        return 0
    if port_alive(a.port, a.host):
        print("[console-8892] 端口 %d 已被占用" % a.port, file=sys.stderr)
        return 3
    _spawn(["--repo-root", root, "--watchdog"], root)  # 保底看门狗：单实例，抢不到锁的自退

    Handler.repo_root = root
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((a.host, a.port), Handler) as httpd:
        httpd.quiet = a.quiet  # type: ignore[attr-defined]
        httpd.daemon_threads = True
        if not a.quiet:
            print("[console-8892] %s" % ("=" * 46))
            print("[console-8892] 仓根   : %s" % root)
            print("[console-8892] 地址   : http://%s:%d" % (a.host, a.port))
            print("[console-8892] 页面   : http://%s:%d/console（实时页，按仓内现状现构建）"
                  % (a.host, a.port))
            print("[console-8892] 端点   : GET /api/overview  GET /api/board  GET /api/doctor  "
                  "GET /api/refresh  GET /api/restart  GET /health")
            print("[console-8892] 口径   : 只读取数；唯一动进程的是 /api/restart（只换本服务进程）")
            print("[console-8892] %s" % ("=" * 46))
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("[console-8892] 收到中断，退出", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
