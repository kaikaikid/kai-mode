# -*- coding: utf-8 -*-
"""记忆控制台写动作令牌口（2026-12-18 工作台完整迁移）：

工作台原生页在 magpie 沙箱里运行（Origin: null），拿不到控制台同源页注入的令牌，
所以 8891 开了 GET /api/action-token。口径：
  1. 白名单 Origin（null / 本机 8891 / magpie 3425）能取到令牌，CORS 回显自身；
  2. 白名单外 Origin（https://evil.example）回 403，且响应体里绝不含令牌；
  3. 无 Origin 的本机进程也能取（它本来就能读令牌文件，不算额外暴露）；
  4. /api/action 没有令牌或令牌错仍是 401——取令牌口不削弱写动作本身的门。

做法：起一个真 Handler 到临时端口，用 http.client 打真请求。
"""

import http.client
import importlib.util
import json
import os
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONSOLE_PY = ROOT / "engine" / "memory" / "hindsight" / "memory_console.py"

TEST_TOKEN = "test-token-for-workbench-migration"


@pytest.fixture()
def console_port(monkeypatch):
    monkeypatch.setenv("KAI_CONSOLE_TOKEN", TEST_TOKEN)
    _spec = importlib.util.spec_from_file_location("kai_memory_console", CONSOLE_PY)
    mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(mod)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
    httpd.daemon_threads = True
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd.server_address[1]
    httpd.shutdown()


def _req(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request(method, path, body=body, headers=headers or {})
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8", "replace")
    hdrs = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, hdrs, raw


def test_allowlisted_origins_get_token(console_port):
    for origin in ("null", "http://127.0.0.1:8891", "http://127.0.0.1:3425"):
        status, headers, raw = _req(
            console_port, "GET", "/api/action-token", headers={"Origin": origin}
        )
        assert status == 200, origin
        assert headers.get("access-control-allow-origin") == origin
        assert json.loads(raw)["token"] == TEST_TOKEN


def test_foreign_origin_gets_403_and_no_token(console_port):
    status, headers, raw = _req(
        console_port,
        "GET",
        "/api/action-token",
        headers={"Origin": "https://evil.example"},
    )
    assert status == 403
    assert TEST_TOKEN not in raw
    assert "access-control-allow-origin" not in headers


def test_no_origin_local_process_gets_token(console_port):
    status, _headers, raw = _req(console_port, "GET", "/api/action-token")
    assert status == 200
    assert json.loads(raw)["token"] == TEST_TOKEN


def test_action_still_requires_token(console_port):
    body = json.dumps({"action": "no-such-action"})
    # 无令牌
    status, _h, _raw = _req(
        console_port,
        "POST",
        "/api/action",
        body=body,
        headers={"Content-Type": "application/json", "Origin": "null"},
    )
    assert status == 401
    # 令牌错
    status, _h, _raw = _req(
        console_port,
        "POST",
        "/api/action",
        body=body,
        headers={
            "Content-Type": "application/json",
            "Origin": "null",
            "X-Kai-Token": "wrong-token",
        },
    )
    assert status == 401
    # 令牌对：进到动作分发，未知动作回 ok=false（不起任何服务）
    status, _h, raw = _req(
        console_port,
        "POST",
        "/api/action",
        body=body,
        headers={
            "Content-Type": "application/json",
            "Origin": "null",
            "X-Kai-Token": TEST_TOKEN,
        },
    )
    assert status == 200
    payload = json.loads(raw)
    assert payload["ok"] is False
    assert "未知操作" in payload["messages"][0]
