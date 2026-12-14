#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T8 只读聚合服务的单测：8892 骨架、四分区、零写端点、CORS 白名单。

覆盖五件事：
  1. server.py 里不存在任何写方法（do_POST / do_PUT / do_DELETE / do_PATCH）；
  2. /api/overview 返回 200 且四大分区齐全，取不到的分区给 available=false 与原因；
  3. CORS 只对 null / 127.0.0.1:3425 / 自身回头，别的一律没有；
  4. OPTIONS 白名单回 204，非白名单回 403；
  5. /api/doctor 走 TTL 缓存，第二次命中缓存不再跑子进程。
"""

import importlib.util
import json
import re
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONSOLE = ROOT / "engine" / "console"
if str(CONSOLE) not in sys.path:
    sys.path.insert(0, str(CONSOLE))

import sources  # noqa: E402

_spec = importlib.util.spec_from_file_location("kai_console_server", CONSOLE / "server.py")
server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(server)


# ── 夹具：假 doctor，别让每个用例跑 10 秒子进程 ──────────────────────

def _fake_doctor(ok=True):
    """用真实存在的判据 id 造读数（假 id 会掉进 other 域，测不出分组）。"""
    checks = [
        {"id": "registry-file", "status": "ok", "detail": "42 条"},
        {"id": "plugin-manifest", "status": "ok" if ok else "fail", "detail": "7 插件 42 技能"},
        {"id": "handoff-slots", "status": "ok", "detail": "六字段齐"},
        {"id": "memory-quality", "status": "ok", "detail": "0 处"},
        {"id": "landing-compare", "status": "ok", "detail": "9 页对齐"},
        {"id": "ui-scale", "status": "ok", "detail": "55 处（基线内）"},
        {"id": "skill-tests", "status": "skip", "detail": "未加 --with-tests"},
    ]
    return {"ok": ok, "checks": checks, "rc": 0 if ok else 1}


def _serve():
    handler = server.Handler
    handler.repo_root = str(ROOT)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    httpd.quiet = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def _get(port, path, origin=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path))
    if origin is not None:
        req.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read().decode("utf-8")


def _options(port, origin):
    req = urllib.request.Request("http://127.0.0.1:%d/api/overview" % port, method="OPTIONS")
    req.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers)


# ── 1. 零写端点 ────────────────────────────────────────────────────

def test_no_write_methods_in_server():
    """只认方法定义，不认注释与文档里的字样（文档里提"没有写方法"是合规的）。"""
    src = (CONSOLE / "server.py").read_text(encoding="utf-8")
    found = re.findall(r"^\s*def\s+do_(POST|PUT|DELETE|PATCH|TRACE)\b", src, re.M)
    assert not found, "8892 不许出现写方法：%s" % found


def test_only_bake_in_read_endpoints():
    src = (CONSOLE / "server.py").read_text(encoding="utf-8")
    assert "/api/overview" in src
    assert "/api/doctor" in src


# ── 2. 四分区 ──────────────────────────────────────────────────────

def test_overview_has_four_sections(monkeypatch):
    monkeypatch.setattr(sources, "_run_doctor", lambda root, timeout=180.0: _fake_doctor())
    sources._DOCTOR_CACHE["payload"] = None
    data = sources.overview(str(ROOT))
    assert data["ok"] is True
    assert set(data["sections"]) == {"manual", "board", "memory", "health"}
    for name, sec in data["sections"].items():
        assert "available" in sec, "分区 %s 缺 available 标注" % name
        if not sec["available"]:
            assert sec.get("reason"), "分区 %s 取不到却没给原因" % name


def test_real_repo_sections_available(monkeypatch):
    monkeypatch.setattr(sources, "_run_doctor", lambda root, timeout=180.0: _fake_doctor())
    sources._DOCTOR_CACHE["payload"] = None
    data = sources.overview(str(ROOT))
    sec = data["sections"]
    assert sec["manual"]["available"] is True
    assert sec["manual"]["page_count"] >= 9
    assert sec["board"]["available"] is True
    assert sec["board"]["flight_count"] >= 1
    assert sec["memory"]["available"] is True
    assert sec["health"]["available"] is True
    assert sec["health"]["total"] == len(_fake_doctor()["checks"])


def test_missing_repo_files_are_reported_not_invented(tmp_path):
    empty = tmp_path / "empty-repo"
    empty.mkdir()
    manual = sources.section_manual(str(empty))
    assert manual["available"] is False and manual["reason"]
    board = sources.section_board(str(empty))
    assert board["available"] is False and board["reason"]
    memory = sources.section_memory(str(empty))
    assert memory["available"] is False and memory["reason"]


def test_health_reports_error_when_doctor_fails(monkeypatch):
    sources._DOCTOR_CACHE["payload"] = None
    monkeypatch.setattr(sources, "_run_doctor",
                        lambda root, timeout=180.0: {"ok": False, "error": "doctor 起不来"})
    sec = sources.section_health(str(ROOT))
    assert sec["available"] is False
    assert "起不来" in sec["reason"]


# ── 3. CORS 白名单 ─────────────────────────────────────────────────

def test_cors_allowed_origins(monkeypatch):
    monkeypatch.setattr(sources, "_run_doctor", lambda root, timeout=180.0: _fake_doctor())
    sources._DOCTOR_CACHE["payload"] = None
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        for origin in ("null", "http://127.0.0.1:3425", "http://127.0.0.1:8892"):
            status, headers, _ = _get(port, "/api/overview", origin=origin)
            assert status == 200
            assert headers.get("Access-Control-Allow-Origin") == origin
    finally:
        httpd.shutdown()


def test_cors_rejects_unknown_origin(monkeypatch):
    monkeypatch.setattr(sources, "_run_doctor", lambda root, timeout=180.0: _fake_doctor())
    sources._DOCTOR_CACHE["payload"] = None
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        status, headers, _ = _get(port, "/api/overview", origin="https://example.com")
        assert status == 200
        assert "Access-Control-Allow-Origin" not in headers
    finally:
        httpd.shutdown()


def test_overview_json_shape_over_http(monkeypatch):
    monkeypatch.setattr(sources, "_run_doctor", lambda root, timeout=180.0: _fake_doctor())
    sources._DOCTOR_CACHE["payload"] = None
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        status, headers, body = _get(port, "/api/overview", origin="null")
        assert status == 200
        assert headers.get("Cache-Control", "").startswith("no-store")
        data = json.loads(body)
        assert set(data["sections"]) == {"manual", "board", "memory", "health"}
    finally:
        httpd.shutdown()


def test_unknown_endpoint_is_404():
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        status, _, body = _get(port, "/api/nope")
        assert status == 404
        assert json.loads(body)["ok"] is False
    finally:
        httpd.shutdown()


# ── 4. OPTIONS ─────────────────────────────────────────────────────

def test_options_204_for_whitelisted():
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        status, headers = _options(port, "null")
        assert status == 204
        assert headers.get("Access-Control-Allow-Origin") == "null"
        assert "GET" in headers.get("Access-Control-Allow-Methods", "")
    finally:
        httpd.shutdown()


def test_options_403_for_foreign_origin():
    httpd = _serve()
    port = httpd.server_address[1]
    try:
        status, headers = _options(port, "https://example.com")
        assert status == 403
        assert "Access-Control-Allow-Origin" not in headers
    finally:
        httpd.shutdown()


# ── 5. doctor 缓存 ─────────────────────────────────────────────────

def test_doctor_cache_hits_second_time(monkeypatch):
    calls = {"n": 0}

    def counting(root, timeout=180.0):
        calls["n"] += 1
        return _fake_doctor()

    monkeypatch.setattr(sources, "_run_doctor", counting)
    sources._DOCTOR_CACHE["payload"] = None
    first = sources.doctor_report(str(ROOT))
    second = sources.doctor_report(str(ROOT))
    assert calls["n"] == 1, "TTL 内第二次不该再跑子进程"
    assert first["cached"] is False
    assert second["cached"] is True
    assert second["checked_at"] == first["checked_at"]
    assert second["cache_age_seconds"] >= 0
    assert second["ttl_seconds"] == 60


def test_doctor_cache_force_refresh(monkeypatch):
    calls = {"n": 0}

    def counting(root, timeout=180.0):
        calls["n"] += 1
        return _fake_doctor()

    monkeypatch.setattr(sources, "_run_doctor", counting)
    sources._DOCTOR_CACHE["payload"] = None
    sources.doctor_report(str(ROOT))
    forced = sources.doctor_report(str(ROOT), force=True)
    assert calls["n"] == 2
    assert forced["cached"] is False


def test_doctor_groups_cover_every_check(monkeypatch):
    payload = _fake_doctor()
    groups = sources.group_checks(payload)
    items = [i for g in groups.values() for i in g["items"]]
    assert len(items) == len(payload["checks"]), "分组不许丢项"
    assert "core" in groups and "manual" in groups
    for g in groups.values():
        assert g["title"] and g["total"] == len(g["items"])
        assert all(i["id"] and i["status"] is not None for i in g["items"])


def test_domain_map_matches_real_checks():
    """域映射必须与 doctorlib.CHECKS 一一对应：不许臆造 id，也不许漏判据。"""
    sys.path.insert(0, str(ROOT / "scripts"))
    from doctorlib import CHECKS  # noqa: E402

    real = {c[0] for c in CHECKS}
    mapped = set(sources.DOMAIN_OF)
    assert not (mapped - real), "映射里写了不存在的判据：%s" % sorted(mapped - real)
    assert not (real - mapped), "有判据没归类：%s" % sorted(real - mapped)
    for domain in set(sources.DOMAIN_OF.values()):
        assert domain in sources.DOMAIN_TITLE, "域 %s 缺中文标题" % domain


# ── 6. 按需刷新（#41/T10）与 doctor 缓存（#42/T11）───────────────

def _reset_refresh():
    sources._REFRESH_STATE.update({"at": 0.0, "ok": None, "detail": "", "duration": None})


def test_refresh_rate_limited_within_60s():
    """连点两次：第二次不许再跑采集，回「刚刷过」+ 上次时间。"""
    _reset_refresh()
    calls = []

    def runner(root, config):
        calls.append(1)
        return 0, "ok"

    first = sources.refresh_board(str(ROOT), runner=runner)
    assert first["refreshed"] is True and first["ok"] is True
    assert first["last_refresh_at"]
    second = sources.refresh_board(str(ROOT), runner=runner)
    assert second["refreshed"] is False
    assert second["reason"] == "刚刷过"
    assert second["last_refresh_at"] == first["last_refresh_at"]
    assert second["next_allowed_in"] > 0
    assert len(calls) == 1, "60 秒内第二次不该再跑采集"
    _reset_refresh()


def test_refresh_failure_returns_previous_board():
    """采集失败：不改仓内字节，把上一次 board.json 和它的年龄交出去。"""
    _reset_refresh()

    def runner(root, config):
        return 3, "写不出"

    out = sources.refresh_board(str(ROOT), runner=runner)
    assert out["refreshed"] is False and out["ok"] is False
    assert out["stale"] is True
    assert out["board"]["available"] is True
    assert out["board"]["flight_count"] >= 1
    assert out["board"]["generated_at"]
    _reset_refresh()


def test_refresh_payload_carries_board_readings():
    _reset_refresh()
    out = sources.refresh_board(str(ROOT), runner=lambda root, config: (0, "ok"))
    assert out["board"]["available"] is True
    assert out["duration_seconds"] is not None
    assert sources.refresh_state()["last_refresh_at"]
    _reset_refresh()


def test_refresh_endpoint_over_http():
    _reset_refresh()
    monkey = sources.refresh_board
    sources.refresh_board = lambda root, board="kai-mode", force=False: {
        "refreshed": False, "reason": "刚刷过", "last_refresh_at": "2026-12-14T10:00:00",
        "board": {"available": True, "flight_count": 17},
    }
    try:
        httpd = _serve()
        port = httpd.server_address[1]
        try:
            status, headers, body = _get(port, "/api/refresh", origin="null")
            assert status == 200
            data = json.loads(body)
            assert data["refreshed"] is False and data["reason"] == "刚刷过"
            assert data["board"]["flight_count"] == 17
        finally:
            httpd.shutdown()
    finally:
        sources.refresh_board = monkey
        _reset_refresh()


def test_doctor_cache_ttl_and_reuse(monkeypatch):
    """doctor 读数 60 秒内复用；带缓存时间与 rc，且不跑 --with-tests。"""
    calls = []

    def fake(root, timeout=180.0):
        calls.append(1)
        return _fake_doctor()

    sources._DOCTOR_CACHE["payload"] = None
    monkeypatch.setattr(sources, "_run_doctor", fake)
    a = sources.doctor_report(str(ROOT))
    b = sources.doctor_report(str(ROOT))
    assert a["cached"] is False and b["cached"] is True
    assert len(calls) == 1
    assert b["checked_at"] and b["cache_age_seconds"] >= 0
    assert a["ttl_seconds"] == sources.DOCTOR_TTL
    assert "rc" in a
    src = (CONSOLE / "sources.py").read_text(encoding="utf-8")
    # 注释里提「不跑 --with-tests」是合规的，要钉的是命令行参数本身
    assert '"--with-tests"' not in src, "聚合服务不该跑带测试的体检"


def test_doctor_script_untouched_by_service():
    """/api/doctor 只读调用 doctor.py，判据零改动（票面硬约束）。"""
    src = (CONSOLE / "sources.py").read_text(encoding="utf-8")
    assert "doctor.py" in src
    assert "from doctorlib import CHECKS" not in src, "聚合服务不许改判据清单"
