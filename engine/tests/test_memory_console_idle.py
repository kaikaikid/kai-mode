# -*- coding: utf-8 -*-
"""控制台空闲休眠收编（#126 设计稿 §5.3）：settings / idle_state / watchdog 判据 /
wake-embed 选模 / CORS allowlist。用真 Handler 起临时端口打真请求验 CORS，
其余走模块级单测（临时 SETTINGS_FILE，不碰运行中的控制台设置）。"""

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
TEST_TOKEN = "idle-test-token"


def load_console(monkeypatch, tmp_path):
    monkeypatch.setenv("KAI_CONSOLE_TOKEN", TEST_TOKEN)
    spec = importlib.util.spec_from_file_location("kai_memory_console_idle", CONSOLE_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.SETTINGS_FILE = str(tmp_path / "console-settings.json")
    return mod


@pytest.fixture()
def console(monkeypatch, tmp_path):
    return load_console(monkeypatch, tmp_path)


# ---------------------------------------------------------------- settings

def test_settings_defaults_and_schema(console):
    s = console.load_settings()
    assert s["idle_minutes"] == 30
    assert s["auto_wake"] is True
    assert s["active_model"] is None
    assert s["schema"] == "kai-console-settings/1"


def test_settings_clamp_and_illegal_fallback(console, tmp_path):
    console.save_settings({"idle_minutes": 99999})
    assert console.load_settings()["idle_minutes"] == 1440
    console.save_settings({"idle_minutes": -5})
    assert console.load_settings()["idle_minutes"] == 0
    # hand-edited garbage falls back instead of crashing the panel
    Path(console.SETTINGS_FILE).write_text(json.dumps({"idle_minutes": "abc"}), encoding="utf-8")
    assert console.load_settings()["idle_minutes"] == 30
    Path(console.SETTINGS_FILE).write_text(json.dumps({"idle_minutes": 2000}), encoding="utf-8")
    assert console.load_settings()["idle_minutes"] == 1440


def test_settings_atomic_write(console, tmp_path):
    console.save_settings({"idle_minutes": 10, "auto_wake": False})
    on_disk = json.loads(Path(console.SETTINGS_FILE).read_text(encoding="utf-8"))
    assert on_disk["idle_minutes"] == 10 and on_disk["auto_wake"] is False
    assert on_disk["schema"] == "kai-console-settings/1"
    assert not Path(console.SETTINGS_FILE + ".tmp").exists()


# ---------------------------------------------------------------- idle_state

def _patch_idle(console, monkeypatch, *, minutes=30, idle=100.0, backend=False, proxy=True):
    monkeypatch.setattr(console, "load_settings", lambda: {
        "idle_minutes": minutes, "auto_wake": True, "load_mmproj": False,
        "active_model": None, "schema": "kai-console-settings/1"})
    monkeypatch.setattr(console, "proxy_activity", lambda: {
        "idle": idle, "count": 7, "waked": 2, "inflight": 3, "waking": False})
    monkeypatch.setattr(console, "port_open",
                        lambda port: backend if port == console.EMBED_PORT else proxy)


def test_idle_state_asleep_when_backend_down_proxy_up(console, monkeypatch):
    _patch_idle(console, monkeypatch)
    st = console.idle_state()
    assert st["asleep"] is True
    assert st["backend_up"] is False
    assert st["idle_sec"] == 100.0
    assert st["requests"] == 7 and st["waked"] == 2 and st["inflight"] == 3
    assert st["limit_sec"] == 1800


def test_idle_state_never_asleep_when_disabled_or_backend_up(console, monkeypatch):
    _patch_idle(console, monkeypatch, minutes=0, backend=False)
    assert console.idle_state()["asleep"] is False
    _patch_idle(console, monkeypatch, minutes=30, backend=True)
    assert console.idle_state()["asleep"] is False


# ---------------------------------------------------------------- watchdog

def test_idle_should_stop_matrix(console):
    f = console.idle_should_stop
    assert f(30, 1800, 0, True, True) is True
    assert f(30, 1799, 0, True, True) is False
    assert f(30, 1800, 1, True, True) is False      # in flight: never unload under a request
    assert f(0, 999999, 0, True, True) is False      # disabled
    assert f(30, None, 0, True, True) is False       # proxy silent: nothing safe to act on
    assert f(30, 1800, 0, False, True) is False
    assert f(30, 1800, 0, True, False) is False


# ---------------------------------------------------------------- wake model pick

def test_wake_embed_uses_remembered_active_model(console, monkeypatch, tmp_path):
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    (models_dir / "remembered.gguf").write_bytes(b"x")
    (models_dir / "aaa-first.gguf").write_bytes(b"x")
    monkeypatch.setattr(console, "MODELS_DIR", str(models_dir))
    console.save_settings({"active_model": "remembered.gguf", "load_mmproj": False})
    exe = tmp_path / "llama-server.exe"
    exe.write_bytes(b"x")
    monkeypatch.setattr(console, "LLAMA_EXE", str(exe))

    spawned = {}
    state = {"up": False}

    def fake_port_open(port):
        return state["up"] if port == console.EMBED_PORT else False

    def fake_spawn(argv, cwd, log_name):
        spawned["argv"] = argv
        state["up"] = True

    monkeypatch.setattr(console, "port_open", fake_port_open)
    monkeypatch.setattr(console, "_spawn", fake_spawn)
    monkeypatch.setattr(console.time, "sleep", lambda _s: None)

    ok, msg = console.do_action("wake-embed", None)
    assert ok, msg
    assert any(str(models_dir / "remembered.gguf") in a for a in spawned["argv"]), spawned


def test_wake_embed_falls_back_when_remembered_model_missing(console, monkeypatch, tmp_path):
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    (models_dir / "default.gguf").write_bytes(b"x")
    monkeypatch.setattr(console, "MODELS_DIR", str(models_dir))
    console.save_settings({"active_model": "gone.gguf", "load_mmproj": False})
    exe = tmp_path / "llama-server.exe"
    exe.write_bytes(b"x")
    monkeypatch.setattr(console, "LLAMA_EXE", str(exe))
    monkeypatch.setattr(console, "_default_embed_model", lambda: "default.gguf")

    spawned = {}
    state = {"up": False}

    def fake_port_open(port):
        return state["up"] if port == console.EMBED_PORT else False

    def fake_spawn(argv, cwd, log):
        spawned.update(argv=argv)
        state["up"] = True

    monkeypatch.setattr(console, "port_open", fake_port_open)
    monkeypatch.setattr(console, "_spawn", fake_spawn)
    monkeypatch.setattr(console.time, "sleep", lambda _s: None)

    ok, msg = console.do_action("wake-embed", None)
    assert ok, msg
    assert any(str(models_dir / "default.gguf") in a for a in spawned["argv"]), spawned


# ---------------------------------------------------------------- mmproj trial

class _FakeProc:
    def __init__(self, exit_code=None):
        self._exit = exit_code

    def poll(self):
        return self._exit


def _setup_mmproj_world(console, monkeypatch, tmp_path):
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    (models_dir / "embed.gguf").write_bytes(b"x")
    (models_dir / "mmproj-embed.gguf").write_bytes(b"x")
    monkeypatch.setattr(console, "MODELS_DIR", str(models_dir))
    exe = tmp_path / "llama-server.exe"
    exe.write_bytes(b"x")
    monkeypatch.setattr(console, "LLAMA_EXE", str(exe))
    console.save_settings({"active_model": "embed.gguf", "load_mmproj": True})
    monkeypatch.setattr(console.time, "sleep", lambda _s: None)
    return models_dir


def test_mmproj_slow_start_keeps_setting_and_single_spawn(console, monkeypatch, tmp_path):
    _setup_mmproj_world(console, monkeypatch, tmp_path)
    spawned = []
    calls = {"port": 0}

    def fake_port_open(port):
        calls["port"] += 1
        return calls["port"] > 40  # slow load: port opens only after many polls

    def fake_spawn(argv, cwd, log_name):
        spawned.append(list(argv))
        return _FakeProc(exit_code=None)  # still loading, never exits

    monkeypatch.setattr(console, "port_open", fake_port_open)
    monkeypatch.setattr(console, "_spawn", fake_spawn)
    ok, msg = console.do_action("wake-embed", None)
    assert ok, msg
    assert len(spawned) == 1, spawned  # no rival plain spawn while mmproj still loading
    assert "--mmproj" in spawned[0]
    assert console.load_settings()["load_mmproj"] is True  # user setting not silently flipped


def test_mmproj_unsupported_exits_fast_then_plain_with_flip(console, monkeypatch, tmp_path):
    _setup_mmproj_world(console, monkeypatch, tmp_path)
    spawned = []
    state = {"up": False}

    def fake_port_open(port):
        return state["up"] if port == console.EMBED_PORT else False

    def fake_spawn(argv, cwd, log_name):
        spawned.append(list(argv))
        if "--mmproj" in argv:
            return _FakeProc(exit_code=1)  # build rejects the flag at once
        state["up"] = True
        return _FakeProc(exit_code=None)

    monkeypatch.setattr(console, "port_open", fake_port_open)
    monkeypatch.setattr(console, "_spawn", fake_spawn)
    ok, msg = console.do_action("wake-embed", None)
    assert ok, msg
    assert len(spawned) == 2
    assert "--mmproj" in spawned[0] and "--mmproj" not in spawned[1]
    assert console.load_settings()["load_mmproj"] is False


# ---------------------------------------------------------------- CORS (real server)

@pytest.fixture()
def console_server(monkeypatch, tmp_path):
    mod = load_console(monkeypatch, tmp_path)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield mod, httpd.server_address[1]
    httpd.shutdown()


def _req(port, method, path, origin=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {"Origin": origin} if origin else {}
    conn.request(method, path, headers=headers)
    resp = conn.getresponse()
    resp.read()
    conn.close()
    return resp.status, resp.getheader("Access-Control-Allow-Origin")


def test_cors_reflects_only_allowlisted_origins(console_server):
    _mod, port = console_server
    good = "http://127.0.0.1:3425"
    status, acao = _req(port, "GET", "/api/status", good)
    assert status == 200 and acao == good
    status, acao = _req(port, "OPTIONS", "/api/action", good)
    assert status == 204 and acao == good


def test_cors_rejects_unknown_origin_and_never_star(console_server):
    _mod, port = console_server
    for method in ("GET", "OPTIONS"):
        status, acao = _req(port, method, "/api/action", "https://evil.example")
        assert acao != "https://evil.example"
        assert acao != "*"
