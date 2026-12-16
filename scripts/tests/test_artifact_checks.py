#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""artifact 域门禁的判据测试：fact-sync（T18）。

artifact-fresh 已于 2026-12-16 移除（页面退役、仓内无发布通道），判据与测例一并删掉。
"""

from __future__ import annotations

import json
import os

from doctorlib import checks_artifact as ca

HOST = "http://127.0.0.1:3425/a/"
AID = "abcd1234efgh5678ijkl9012"


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _fake_repo(
    root,
    plugins=2,
    skills_each=3,
    said_plugins=2,
    said_skills=6,
    with_entry=True,
    adr_files=2,
    said_adr=2,
):
    """最小仓：手册面 + plugin-check 正本 + ADR 目录 + pages.json。"""
    _write(
        os.path.join(root, "manual", "index.html"),
        "<p>%d 个插件、%d 份技能</p>" % (said_plugins, said_skills),
    )
    _write(os.path.join(root, "manual", "skills.html"), "<p>%d 个技能</p>" % said_skills)
    _write(
        os.path.join(root, "scripts", "plugin-check.py"),
        "def discover(root):\n"
        "    plugins = {}\n"
        "    for i in range(%d):\n"
        "        plugins['p%%d' %% i] = {'skills': {'s%%d' %% j: '1.0.0' for j in range(%d)}}\n"
        "    return plugins, []\n" % (plugins, skills_each),
    )
    for i in range(adr_files):
        _write(os.path.join(root, "docs", "adr", "000%d-x.md" % (i + 1)), "# ADR\n")
    _write(os.path.join(root, "docs", "adr", "README.md"), "共 %d 份 ｜ accepted %d\n" % (said_adr, said_adr))

    entries = []
    if with_entry:
        entries.append({"id": "console-center", "label": "中控台", "href": HOST + AID + "/", "kind": "artifact", "artifact": AID})
    _write(
        os.path.join(root, "ui", "pages.json"),
        json.dumps({"version": 2, "artifact_host": HOST, "entries": entries}, ensure_ascii=False),
    )
    return root


def test_fact_sync_green_on_this_repo():
    """本仓手册与正本同源：技能数、插件数、ADR、默认入口都该对上。"""
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    status, detail = ca.chk_fact_sync(repo)
    assert status == "ok", detail
    assert "插件" in detail and "技能" in detail


def test_fact_sync_red_when_manual_number_is_stale(tmp_path, monkeypatch):
    """手册写 9 个技能、正本只有 6 个 —— 旧话，判红。"""
    monkeypatch.setenv(ca.ARTIFACT_HOME_ENV, str(tmp_path / "no-artifacts"))
    repo = _fake_repo(str(tmp_path / "repo"), plugins=2, skills_each=3, said_skills=9)
    status, detail = ca.chk_fact_sync(repo)
    assert status == "fail"
    assert "技能数" in detail and "9" in detail and "6" in detail


def test_fact_sync_red_without_default_entry(tmp_path, monkeypatch):
    """中控台没登记进 pages.json —— 默认入口缺位，判红。"""
    monkeypatch.setenv(ca.ARTIFACT_HOME_ENV, str(tmp_path / "no-artifacts"))
    repo = _fake_repo(str(tmp_path / "repo"), with_entry=False)
    status, detail = ca.chk_fact_sync(repo)
    assert status == "fail"
    assert "console-center" in detail


def test_fact_sync_red_when_adr_index_behind(tmp_path, monkeypatch):
    """索引写共 5 份、正文只有 2 份 —— 派生视图没重跑，判红。"""
    monkeypatch.setenv(ca.ARTIFACT_HOME_ENV, str(tmp_path / "no-artifacts"))
    repo = _fake_repo(str(tmp_path / "repo"), adr_files=2, said_adr=5)
    status, detail = ca.chk_fact_sync(repo)
    assert status == "fail"
    assert "ADR" in detail
