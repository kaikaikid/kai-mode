# -*- coding: utf-8 -*-
"""G6 三张视图生成器：候选 JSON 形状与正反例。"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "g6_views.py"


def _load():
    spec = importlib.util.spec_from_file_location("g6_views", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_three_views_are_schema_shaped():
    mod = _load()
    reg = mod.load_registry(str(ROOT))
    tracked = mod.tracked_files(str(ROOT))
    assert tracked, "pinned revision 文件集不应为空"
    for name in ("rules", "skills", "projects"):
        doc = mod.BUILDERS[name](str(ROOT), reg, tracked, "showcase")
        assert doc["schema_version"] == 1
        assert doc["diagram_type"] == "architecture"
        assert doc["meta"]["title"] and doc["meta"]["output"].endswith(".html")
        assert doc["components"], f"{name} 不应产出空图"
        ids = {c["id"] for c in doc["components"]}
        assert len(ids) == len(doc["components"]), f"{name} 节点 id 必须唯一"
        for c in doc["components"]:
            assert c["type"] in ("frontend", "backend", "database", "cloud",
                                 "security", "messagebus", "external")
            assert len(c["size"]) == 2 and all(v > 0 for v in c["size"])
            for s in c.get("sources", []):
                assert s["path"] in tracked, f"{name} 挂的源必须在 pinned revision 内"
        for b in doc["boundaries"]:
            assert set(b["wraps"]) <= ids, f"{name} 边界包了不存在的节点"
        for conn in doc["connections"]:
            assert conn["from"] in ids and conn["to"] in ids


def test_missing_registry_file_is_red(tmp_path):
    mod = _load()
    try:
        mod.load_registry(str(tmp_path))
    except OSError:
        return
    raise AssertionError("缺 registry 时必须报错，不许静默出空图")


def test_publish_ok_rejects_error_shaped_responses():
    """发布判定只认带 Published 回执的 result；isError／JSON-RPC error／非 JSON 一律判失败。"""
    mod = _load()
    good = ('event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"content":'
            '[{"text":"Published \\"G6 · 规范体系\\": http://127.0.0.1:3425/a/x/ id: x, version 1."}],'
            '"isError":false}}')
    ok, detail = mod._publish_ok(good)
    assert ok and "Published" in detail

    assert mod._publish_ok('data: {"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"boom"}],'
                           '"isError":true}}')[0] is False
    assert mod._publish_ok('data: {"jsonrpc":"2.0","id":1,"error":{"code":-32602,'
                           '"message":"bad args"}}')[0] is False
    assert mod._publish_ok("not json at all")[0] is False
    assert mod._publish_ok('data: {"jsonrpc":"2.0","id":1,"result":{"content":[]}}')[0] is False
