# -*- coding: utf-8 -*-
"""锁内 external 段（ADR-0049 W7 审查装备登记面）的测试。

判的是登记质量，不是装备有没有装好：
  正例：missing + reason 全 → 不报；installed + 四字段全 → 不报；锁里没 external → 不报。
  反例：missing 缺 reason、installed 缺溯源、status 写错、条目不是对象、external 不是对象。
另外锁死一条关键行为：--bump 重写锁时必须把 external 原样带走（否则刷一次锁抹一次登记）。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1] / "plugin-check.py"


def _mod():
    spec = importlib.util.spec_from_file_location("plugin_check", SPEC)
    m = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(m)
    return m


def _installed(**over):
    item = {
        "kind": "review-tool",
        "status": "installed",
        "surface": "审查取证链",
        "source_url": "https://example.invalid/ocr",
        "source_ref": "v1.2.3",
        "source_sha256": "0" * 64,
        "audited_on": "2026-12-04",
    }
    item.update(over)
    return {"ocr": item}


def test_missing_with_reason_is_accepted():
    m = _mod()
    lock = {"external": {"ocr": {"kind": "review-tool", "status": "missing",
                                 "surface": "审查取证链", "reason": "本机无 ocr 可执行文件"}}}
    assert m.check_external(lock) == []


def test_installed_with_full_provenance_is_accepted():
    m = _mod()
    assert m.check_external({"external": _installed()}) == []


def test_absent_section_is_accepted():
    m = _mod()
    assert m.check_external({}) == []


def test_missing_without_reason_fails():
    m = _mod()
    lock = {"external": {"ocr": {"kind": "review-tool", "status": "missing", "surface": "审查取证链"}}}
    problems = m.check_external(lock)
    assert problems and "reason" in problems[0]


def test_installed_without_provenance_fails():
    m = _mod()
    lock = {"external": _installed(source_sha256=None, audited_on=None)}
    problems = m.check_external(lock)
    assert len(problems) == 1
    assert "source_sha256" in problems[0] and "audited_on" in problems[0]


def test_surface_is_required_even_when_missing():
    m = _mod()
    lock = {"external": {"ocr": {"kind": "review-tool", "status": "missing",
                                 "surface": "", "reason": "没装"}}}
    problems = m.check_external(lock)
    assert problems and "surface" in problems[0]


def test_bad_status_fails():
    m = _mod()
    lock = {"external": {"ocr": {"kind": "review-tool", "status": "pending",
                                 "surface": "x", "reason": "x"}}}
    problems = m.check_external(lock)
    assert problems and "status" in problems[0]


def test_non_object_entry_fails():
    m = _mod()
    assert m.check_external({"external": {"ocr": "missing"}}) == ["external.ocr：条目必须是对象"]


def test_non_object_section_fails():
    m = _mod()
    assert m.check_external({"external": ["ocr"]}) == ["锁文件 external 段必须是对象"]


def test_build_lock_carries_external_over():
    """bump 走 build_lock：external 必须原样保留，不能因为 discover 看不到就丢掉。"""
    m = _mod()
    ext = {"ocr": {"kind": "review-tool", "status": "missing",
                   "surface": "审查取证链", "reason": "本机没装"}}
    lock = m.build_lock({}, ext)
    assert lock["external"] == ext
    assert lock["plugins"] == {}
    assert lock["schema"] == m.LOCK_SCHEMA


def test_build_lock_defaults_to_empty_external():
    m = _mod()
    assert m.build_lock({})["external"] == {}
