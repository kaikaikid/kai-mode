#!/usr/bin/env python3
"""看板实时服务：把 boards/<board>/ 目录以 CORS + no-store 暴露给 artifact 页面。

为什么需要它：任务看板以 magpie artifact（http://127.0.0.1:3425/a/<id>/）发布，
artifact 只存发布那一刻的 index.html 快照，读不到仓里的 board.json，于是页面
永远显示旧数据。本服务把看板目录实时暴露在本机端口上，artifact 侧的外壳页面
用 iframe 指向它，刷新由 refresh_tick 写盘，页面即可真正动态。

用法：
    python scripts/board_live.py --repo-root . --board kai-mode --port 8791
    python scripts/board_live.py --dir boards/kai-mode --port 8791 --quiet

自愈：--ensure 只在端口没有响应时启动；已被 systemd/计划任务反复调用也不会叠加。
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import socket
import socketserver
import sys
import threading
import time
import urllib.request

DEFAULT_DIR = os.path.join("boards", "kai-mode")
DEFAULT_PORT = 8791

# CORS 白名单：只放行本机看板真正的两个消费方——artifact 页（3425）与看板实时服务自身。
# 以前是 "*"，等于把仓里看板数据对任意网页敞开：任何站点都能在本机上下文读这份数据。
# null 留给 file:// 打开的本地外壳页；localhost 与 127.0.0.1 视为同一台机，两个都放。
ALLOWED_ORIGINS = frozenset({
    "null",
    "http://127.0.0.1:3425",
    "http://localhost:3425",
    "http://127.0.0.1:8791",
    "http://localhost:8791",
    "http://127.0.0.1:8892",
    "http://localhost:8892",
})


def origin_allowed(origin: str) -> bool:
    return origin in ALLOWED_ORIGINS


class Handler(http.server.SimpleHTTPRequestHandler):
    """静态服务 + 白名单 CORS + 禁止缓存。"""

    live_dir = ""

    def end_headers(self):
        origin = self.headers.get("Origin") or ""
        # 白名单外的 Origin 一律不下发 Allow-Origin：浏览器侧就是拒绝，
        # 服务端不回 "其他值" 兜底，免得看起来像放行了。
        if origin and origin_allowed(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Range, If-None-Match")
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def do_OPTIONS(self):  # noqa: N802
        origin = self.headers.get("Origin") or ""
        if origin and not origin_allowed(origin):
            self.send_response(403)
            self.end_headers()
            return
        self.send_response(204)
        self.end_headers()

    def log_message(self, fmt, *args):  # noqa: A003
        if not self.server.quiet:  # type: ignore[attr-defined]
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def port_alive(port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def serve(directory: str, port: int, host: str, quiet: bool) -> None:
    Handler.live_dir = directory
    handler = functools.partial(Handler, directory=directory)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((host, port), handler) as httpd:
        httpd.quiet = quiet  # type: ignore[attr-defined]
        ready = os.path.join(directory, "board.json")
        print("[board-live] serving %s at http://%s:%d/" % (ready, host, port))
        print("[board-live] shell page expects http://%s:%d/index.html" % (host, port))
        httpd.serve_forever()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="看板实时服务（CORS + no-store）")
    ap.add_argument("--repo-root", default=".", help="仓库根目录")
    ap.add_argument("--board", default="kai-mode", help="看板目录名（boards/<board>）")
    ap.add_argument("--dir", default="", help="直接指定看板目录，优先于 --repo-root/--board")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--ensure", action="store_true", help="端口已存活则直接退出 0")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    d = a.dir or os.path.join(a.repo_root, "boards", a.board)
    d = os.path.abspath(d)
    if not os.path.isdir(d):
        print("[board-live] 目录不存在：%s" % d, file=sys.stderr)
        return 2
    if a.ensure and port_alive(a.port):
        if not a.quiet:
            print("[board-live] 端口 %d 已存活，跳过启动" % a.port)
        return 0
    if port_alive(a.port):
        print("[board-live] 端口 %d 已被占用" % a.port, file=sys.stderr)
        return 3
    serve(d, a.port, a.host, a.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
