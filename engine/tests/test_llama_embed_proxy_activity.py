# -*- coding: utf-8 -*-
"""嵌入代理活动上报与按需唤醒（#126 设计稿 §5.2/§5.3）：_touch 只认真实请求、
inflight 计数在成功/失败后归零、wake_backend 单飞只发一次、auto_wake=false
直接失败不发唤醒、唤醒 POST 带 X-Kai-Token。用假 urlopen/backend_up 替身，
不碰真后端与控制台进程。"""

import asyncio
import importlib.util
import json
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PROXY_PY = ROOT / "engine" / "memory" / "hindsight" / "llama_embed_proxy.py"


def load_proxy():
    spec = importlib.util.spec_from_file_location("kai_llama_embed_proxy", PROXY_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def proxy():
    mod = load_proxy()
    mod._STATE.update({"last": 0.0, "count": 0, "waked": 0, "wake_last": 0.0,
                       "inflight": 0, "waking": False})
    mod._WAKE["evt"] = None
    mod.WAKE_WAIT = 2.0
    yield mod
    mod._STATE.update({"count": 0, "inflight": 0, "waking": False})
    mod._WAKE["evt"] = None


class _FakeResp:
    def __init__(self, body=b"{}"):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


# ---------------------------------------------------------------- activity

def test_touch_counts_and_resets_idle(proxy):
    proxy._touch()
    proxy._touch()
    assert proxy._STATE["count"] == 2
    assert proxy._STATE["last"] > 0


def test_health_and_activity_do_not_touch(proxy):
    asyncio.run(proxy.health())
    act = asyncio.run(proxy._activity())
    assert proxy._STATE["count"] == 0
    assert act["active"] == act["inflight"] == 0


def test_embeddings_inflight_returns_to_zero_on_success_and_failure(proxy, monkeypatch):
    async def fake_ok(req):
        assert proxy._STATE["inflight"] == 1
        return {"ok": True}

    monkeypatch.setattr(proxy, "_embeddings", fake_ok)
    asyncio.run(proxy.embeddings({"input": "x"}))
    assert proxy._STATE["inflight"] == 0

    async def fake_boom(req):
        raise RuntimeError("boom")

    monkeypatch.setattr(proxy, "_embeddings", fake_boom)
    with pytest.raises(RuntimeError):
        asyncio.run(proxy.embeddings({"input": "x"}))
    assert proxy._STATE["inflight"] == 0


# ---------------------------------------------------------------- wake path

def _install_wake_fakes(proxy, monkeypatch, *, wake_ok=True, posts=None):
    """backend_up: False until the (fake) console POST flips state['up']."""
    state = {"up": False}
    monkeypatch.setattr(proxy, "backend_up", lambda timeout=0.8: state["up"])
    monkeypatch.setattr(proxy, "_auto_wake_allowed", lambda: True)

    def fake_urlopen(req, timeout=None):
        posts.append(req)
        if wake_ok:
            state["up"] = True
        return _FakeResp()

    monkeypatch.setattr(proxy.urllib.request, "urlopen", fake_urlopen)
    return state


def test_wake_backend_posts_once_with_token(proxy, monkeypatch):
    posts = []
    _install_wake_fakes(proxy, monkeypatch, posts=posts)
    monkeypatch.setenv("KAI_CONSOLE_TOKEN", "tok-123")
    assert proxy.wake_backend() is True
    assert proxy._STATE["waked"] == 1
    assert len(posts) == 1
    req = posts[0]
    assert json.loads(req.data.decode()) == {"action": "wake-embed"}
    assert req.get_header("X-kai-token") == "tok-123"


def test_wake_backend_timeout_false(proxy, monkeypatch):
    posts = []
    _install_wake_fakes(proxy, monkeypatch, wake_ok=False, posts=posts)
    proxy.WAKE_WAIT = 0.2
    assert proxy.wake_backend() is False
    assert proxy._STATE["waked"] == 0


def test_wake_backend_console_error_false(proxy, monkeypatch):
    _install_wake_fakes(proxy, monkeypatch, wake_ok=False, posts=[])

    def boom(req, timeout=None):
        raise OSError("console 500")

    monkeypatch.setattr(proxy.urllib.request, "urlopen", boom)
    proxy.WAKE_WAIT = 0.2
    assert proxy.wake_backend() is False


def test_wake_backend_auto_wake_false_never_posts(proxy, monkeypatch):
    posts = []
    _install_wake_fakes(proxy, monkeypatch, posts=posts)
    monkeypatch.setattr(proxy, "_auto_wake_allowed", lambda: False)
    assert proxy.wake_backend() is False
    assert posts == []


def test_refresh_auto_wake_cache_from_console_status(proxy, monkeypatch):
    def fake_urlopen(req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert "/api/status" in url
        return _FakeResp(json.dumps({"idle": {"auto_wake": False}}).encode())

    monkeypatch.setattr(proxy.urllib.request, "urlopen", fake_urlopen)
    proxy._STATE["auto_wake"] = True
    proxy._refresh_auto_wake_cache()
    assert proxy._STATE["auto_wake"] is False
    assert proxy._auto_wake_allowed() is False


def test_refresh_auto_wake_cache_keeps_last_on_failure(proxy, monkeypatch):
    def boom(req, timeout=None):
        raise OSError("console down")

    monkeypatch.setattr(proxy.urllib.request, "urlopen", boom)
    proxy._STATE["auto_wake"] = False
    proxy._refresh_auto_wake_cache()
    assert proxy._STATE["auto_wake"] is False  # last known policy survives a failed refresh


def test_wake_backend_single_flight_under_concurrency(proxy, monkeypatch):
    posts = []
    state = {"up": False}
    monkeypatch.setattr(proxy, "backend_up", lambda timeout=0.8: state["up"])
    monkeypatch.setattr(proxy, "_auto_wake_allowed", lambda: True)

    def slow_urlopen(req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url.endswith("/api/action"):
            posts.append(req)
            time.sleep(0.3)
            state["up"] = True
        return _FakeResp()

    monkeypatch.setattr(proxy.urllib.request, "urlopen", slow_urlopen)
    results = []
    threads = [threading.Thread(target=lambda: results.append(proxy.wake_backend()))
               for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert results == [True] * 5
    assert len(posts) == 1
    assert proxy._STATE["waked"] == 1
