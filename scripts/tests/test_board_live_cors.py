# -*- coding: utf-8 -*-
"""T10（#41）看板实时服务的 CORS 收窄：8791 不再对任意站点放行。

票面口径：
  1. 8791 不再回 `Access-Control-Allow-Origin: *`；
  2. 白名单内的 Origin 回显自身（3425 artifact 页 / file:// 的 null / 本机 8892）；
  3. 白名单外的 Origin（https://example.com）一个 Allow-Origin 都不给；
  4. OPTIONS 同样按白名单分 204 / 403；
  5. 30 分钟计划任务的入口参数没被改坏（board_live_ensure.vbs 仍用原参数）。

做法：起一个真 8791 Handler 到临时端口，用 http.client 打真请求——比读源码断言可信。
"""

import importlib.util
import os
import socket
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

_spec = importlib.util.spec_from_file_location("kai_board_live", SCRIPTS / "board_live.py")
board_live = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(board_live)


@pytest.fixture()
def live_port(tmp_path):
    """把 boards/kai-mode 拷一份到临时目录当静态根，避免测试写仓。"""
    site = tmp_path / "site"
    (site / "boards" / "kai-mode").mkdir(parents=True)
    (site / "boards" / "kai-mode" / "board.json").write_text(
        '{"generated_at": "2026-12-14T10:00:00", "flights": []}', encoding="utf-8")

    handler = board_live.Handler
    handler.live_dir = str(site)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: handler(*a, directory=str(site), **k))
    httpd.quiet = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield httpd.server_address[1]
    httpd.shutdown()


def _req(port, method="GET", origin=None, path="/boards/kai-mode/board.json"):
    raw = "%s %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n" % (method, path, port)
    if origin is not None:
        raw += "Origin: %s\r\n" % origin
    raw += "Connection: close\r\n\r\n"
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        s.sendall(raw.encode("latin-1"))
        chunks = []
        while True:
            buf = s.recv(65536)
            if not buf:
                break
            chunks.append(buf)
    finally:
        s.close()
    head = b"".join(chunks).split(b"\r\n\r\n", 1)[0].decode("latin-1")
    lines = head.split("\r\n")
    status = int(lines[0].split()[1])
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers


def test_no_wildcard_cors_header_anywhere():
    """源码层面钉死：8791 里不许再出现 Access-Control-Allow-Origin: *。"""
    src = (SCRIPTS / "board_live.py").read_text(encoding="utf-8")
    assert '"Access-Control-Allow-Origin", "*"' not in src
    assert "Access-Control-Allow-Origin" in src, "白名单回显这行得留着，否则全站点都被拒"


def test_allowed_origin_is_echoed(live_port):
    for origin in ("null", "http://127.0.0.1:3425", "http://127.0.0.1:8892"):
        status, headers = _req(live_port, origin=origin)
        assert status == 200
        assert headers.get("access-control-allow-origin") == origin
        assert headers.get("vary") == "Origin"


def test_foreign_origin_gets_no_cors_header(live_port):
    status, headers = _req(live_port, origin="https://example.com")
    assert status == 200, "数据本身照给本机，但浏览器侧会因为缺 Allow-Origin 而拒绝"
    assert "access-control-allow-origin" not in headers


def test_no_origin_request_still_serves(live_port):
    """非浏览器请求（无 Origin）不受影响，命令行 curl 照常能读。"""
    status, headers = _req(live_port)
    assert status == 200
    assert "access-control-allow-origin" not in headers


def test_options_whitelist_split(live_port):
    status, headers = _req(live_port, method="OPTIONS", origin="http://127.0.0.1:3425")
    assert status == 204
    assert headers.get("access-control-allow-origin") == "http://127.0.0.1:3425"

    status, headers = _req(live_port, method="OPTIONS", origin="https://evil.example")
    assert status == 403
    assert "access-control-allow-origin" not in headers


def test_allowlist_is_a_finite_set():
    """白名单必须是有限集合，不是「任意 127.0.0.1」这种通配。"""
    assert isinstance(board_live.ALLOWED_ORIGINS, frozenset)
    assert "*" not in board_live.ALLOWED_ORIGINS
    assert len(board_live.ALLOWED_ORIGINS) <= 10


def test_ensure_vbs_entry_args_unchanged():
    """30 分钟计划任务调的就是这个 vbs，参数不许动（票面 AC3）。"""
    vbs = (SCRIPTS / "board_live_ensure.vbs").read_text(encoding="utf-8", errors="replace")
    assert "--repo-root" in vbs and "--board kai-mode" in vbs
    assert "--port 8791" in vbs and "--ensure" in vbs
