# -*- coding: utf-8 -*-
"""R10 FTS 读接口契约：纯读＋显式 stale 报告，limit 1..50 稳定拒绝。

删除测试：读路径重加 subprocess 同步、limit 越界被透成无限制查询、
sync 入口被删，都会在这里变红。
"""
import inspect
import json
import os
import sqlite3
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
HINDSIGHT_DIR = os.path.join(HERE, "..", "memory", "hindsight")
HINDSIGHT_DIR = os.path.abspath(HINDSIGHT_DIR)
FTS_DIR = os.path.join(HINDSIGHT_DIR, "fts")

sys.path.insert(0, FTS_DIR)
sys.path.insert(0, HINDSIGHT_DIR)
import _bootstrap  # noqa: E402,F401
import hindsight_fts as hf  # noqa: E402
from adapt.adapters import fts as adapter  # noqa: E402


class FakeRegistry:
    def __init__(self):
        self.handlers = {}

    def tool(self, name, description, input_schema):
        def deco(fn):
            self.handlers[name] = fn
            return fn
        return deco


@pytest.fixture()
def tools():
    reg = FakeRegistry()
    adapter.register(reg)
    return reg.handlers


# --- limit 契约 -----------------------------------------------------------

@pytest.mark.parametrize("bad", [-1, 0, 51, 1000, "x", None, 3.5])
def test_search_limit_out_of_range_rejected(bad):
    with pytest.raises(ValueError):
        hf.search("assistant:x", "query", bad)


def test_search_limit_edges_ok():
    assert hf._check_limit(1) == 1
    assert hf._check_limit(50) == 50
    assert hf._check_limit("5") == 5


def test_cmd_query_rejects_limit_51(capsys):
    with pytest.raises(SystemExit) as e:
        hf.cmd_query("assistant:x", "query", 51)
    assert e.value.code == 2
    assert "1..50" in capsys.readouterr().out


def test_adapter_limit_rejected_without_touching_index(tools, monkeypatch):
    def bomb(*a, **k):
        raise AssertionError("read must validate limit before touching index")
    monkeypatch.setattr(adapter, "search", bomb)
    text, is_error = tools["memory_fts_search"](
        {"bank_id": "assistant:x", "query": "q", "limit": -1})
    assert is_error is True
    assert "1..50" in text or "越界" in text


# --- 读路径纯读 -----------------------------------------------------------

def test_read_returns_envelope_with_stale_flag(tools, monkeypatch):
    monkeypatch.setattr(adapter, "search", lambda b, q, n: [
        {"memory_id": "m1", "snippet": "[q] hit", "score": 0.5}])
    monkeypatch.setattr(adapter, "index_staleness", lambda: (True, "index age 999s"))
    adapter.set_sync_runner(lambda: (_ for _ in ()).throw(
        AssertionError("read path must never call sync")))
    try:
        text, is_error = tools["memory_fts_search"](
            {"bank_id": "assistant:x", "query": "q", "limit": 5})
    finally:
        adapter.set_sync_runner(None)
    assert is_error is False
    payload = json.loads(text)
    assert payload["results"][0]["memory_id"] == "m1"
    assert payload["index_stale"] is True


def test_zero_hits_routes_to_recall_and_reports_stale(tools, monkeypatch):
    monkeypatch.setattr(adapter, "search", lambda b, q, n: [])
    monkeypatch.setattr(adapter, "index_staleness",
                        lambda: (True, "index age 999s exceeds 300s"))
    text, is_error = tools["memory_fts_search"](
        {"bank_id": "assistant:x", "query": "q"})
    assert is_error is True
    assert "fallback to Hindsight recall" in text
    assert "stale" in text


def test_read_path_spawns_no_subprocess():
    src = inspect.getsource(adapter)
    assert "maybe_lazy_sync" not in src  # 旧 lazy 同步已删除
    assert "SYNC_INTERVAL" not in src
    # 读 handler 的全局引用里不许有 subprocess（精确到字节码，不靠注释措辞）；
    # subprocess 只许活在显式的 _default_sync_runner 里。
    reg = FakeRegistry()
    adapter.register(reg)
    read_fn = reg.handlers["memory_fts_search"]
    assert "subprocess" not in read_fn.__code__.co_names


def test_index_staleness_is_read_only(tmp_path, monkeypatch):
    dbp = tmp_path / "fts.sqlite3"
    con = sqlite3.connect(str(dbp))
    con.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")
    con.execute("INSERT INTO meta VALUES ('last_sync', '2026-12-03T10:00:00')")
    con.execute("INSERT INTO meta VALUES ('last_full_rebuild', '2026-12-03T10:00:00')")
    con.commit()
    con.close()
    before = (os.path.getmtime(str(dbp)), open(str(dbp), "rb").read())
    monkeypatch.setattr(adapter, "DB_PATH", str(dbp))
    stale, detail = adapter.index_staleness(now=1_000_000_000.0)  # 远早于 meta
    assert stale is False, detail
    stale, _ = adapter.index_staleness(now=9_999_999_999.0)  # 远晚于 meta
    assert stale is True
    after = (os.path.getmtime(str(dbp)), open(str(dbp), "rb").read())
    assert before == after  # 只读：mtime/内容都不许动


def test_missing_index_reports_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(adapter, "DB_PATH", str(tmp_path / "nope.sqlite3"))
    stale, detail = adapter.index_staleness()
    assert stale is True
    assert detail


# --- 同步是显式动作 --------------------------------------------------------

def test_sync_is_explicit_tool(tools):
    assert "memory_fts_sync" in tools  # 读之外，同步有独立入口
    adapter.set_sync_runner(lambda: ('{"mode": "sync"}', False))
    try:
        text, is_error = tools["memory_fts_sync"]({})
    finally:
        adapter.set_sync_runner(None)
    assert (text, is_error) == ('{"mode": "sync"}', False)
