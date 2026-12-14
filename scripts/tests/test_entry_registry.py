#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""入口口径与重复页处置的单测（T7）。

钉四件事：
  1. 一个入口口径：同一 id 在 entries 与 nav 里必须是同一个 href；
  2. 一个不 404 的入口：结构快照是现场生成件、不入库，入口必须挂在入库壳页上；
  3. 一份手册：四份已知重复页不许物理删除，必须留档 + 打 kai-retired + 移出导航；
  4. 数字同源：界面入口数取注册表 entries 长度，aria-label 不许写死。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from doctorlib import checks_ui as cu  # noqa: E402

PAGES = os.path.join(REPO, "ui", "pages.json")
UI_JS = os.path.join(REPO, "ui", "kai-ui.js")
DIST_JS = os.path.join(REPO, "ui", "dist", "kai-ui.js")
STRUCT_ENTRY = os.path.join(REPO, "ui", "dist", "structure-entry.html")


def _read(p):
    with open(p, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _pages():
    return json.loads(_read(PAGES))


def _entries_map(data):
    return {e["id"]: e["href"] for e in data.get("entries") or []}


def _nav_items(data):
    out = []
    for g in data.get("nav") or []:
        out.extend(g.get("items") or [])
    return out


# ── 1. 一个入口口径 ────────────────────────────────────────────────

def test_same_id_points_to_same_href_in_entries_and_nav():
    data = _pages()
    entries = _entries_map(data)
    for item in _nav_items(data):
        iid = item.get("id")
        if iid in entries:
            assert entries[iid].split("#")[0] == item["file"].split("#")[0], \
                "%s 有两套入口：entries=%s nav=%s" % (iid, entries[iid], item["file"])


def test_registry_is_self_consistent():
    status, detail = cu.chk_ui_registry(REPO)
    assert status == "ok", detail


def test_registry_ids_are_unique_and_present():
    data = _pages()
    ids = [e["id"] for e in data["entries"]]
    assert len(ids) == len(set(ids))
    assert {"manual", "structure", "troubleshoot"} <= set(ids)


# ── 2. 结构快照入口不 404 ──────────────────────────────────────────

def test_structure_entry_is_a_tracked_shell_page():
    data = _pages()
    href = _entries_map(data)["structure"]
    assert not re.match(r"^https?://", href), "入口不能只靠远端 artifact"
    assert os.path.isfile(os.path.join(REPO, href)), "入口目标不在仓库里"
    assert os.path.isfile(STRUCT_ENTRY)
    shell = _read(STRUCT_ENTRY)
    # 壳页必须真的指向现场快照，并给出没生成时的出路
    assert "kai-mode-structure-flow.html" in shell
    assert "build_kai_mode_map.py" in shell


def test_structure_snapshot_itself_stays_out_of_git():
    """快照不入库是既定口径（含 HEAD／哈希／mtime）；入口靠壳页，不靠把快照塞进仓库。"""
    ignore = _read(os.path.join(REPO, ".gitignore"))
    assert "/kai-mode-structure-flow.html" in ignore


def test_new_clone_keeps_a_live_entry():
    """模拟新 clone：只有入库文件。壳页必须在库里，快照可以不在。"""
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "ui/dist/structure-entry.html", "kai-mode-structure-flow.html"],
            cwd=REPO, capture_output=True, text=True, encoding="utf-8", timeout=30,
        ).stdout.split()
    except (OSError, subprocess.SubprocessError):
        pytest.skip("本机没有 git，跳过新 clone 模拟")
    assert "ui/dist/structure-entry.html" in tracked, "壳页没入库，新 clone 后入口必 404"
    assert "kai-mode-structure-flow.html" not in tracked, "现场快照不该入库"


# ── 3. 四份重复页：留档 + 退役标记 + 不在导航 ──────────────────────

@pytest.mark.parametrize("dup", cu.RETIRED_DUPES)
def test_duplicate_page_kept_and_marked_retired(dup):
    path = os.path.join(REPO, dup)
    assert os.path.isfile(path), "重复页被物理删除，应留档：%s" % dup
    assert "kai-retired" in _read(path), "重复页没打退役标记、也没进门禁：%s" % dup


def test_retired_pages_are_not_in_nav():
    data = _pages()
    nav_files = {it["file"].split("#")[0] for it in _nav_items(data)
                 if not re.match(r"^https?://", it.get("file", ""))}
    for dup in cu.RETIRED_DUPES:
        assert dup not in nav_files, "退役页仍挂在导航：%s" % dup


def test_legacy_full_map_is_out_of_nav_but_kept():
    data = _pages()
    nav_files = {it.get("file") for it in _nav_items(data)}
    assert "manual/assets/full-map.html" not in nav_files
    assert os.path.isfile(os.path.join(REPO, "manual", "assets", "full-map.html"))


# ── 4. 数字同源：界面显示数 = 注册表条目数 = aria-label ────────────

def test_entry_count_is_not_hardcoded():
    js = _read(UI_JS)
    assert 'aria-label="四入口"' not in js, "入口数被写死在 aria-label 里"
    assert "entryCount" in js
    assert re.search(r"aria-label=\"页面入口 '\s*\+\s*entryCount", js), \
        "aria-label 必须由 entries 长度拼出来"


def test_entry_count_comes_from_entries_array():
    js = _read(UI_JS)
    assert re.search(r"entryCount\s*=\s*\(PAGES\.entries\s*\|\|\s*\[\]\)\.length", js)


def test_dist_shell_inlines_current_registry():
    if not os.path.isfile(DIST_JS):
        pytest.skip("dist 外壳还没生成")
    jsd = _read(DIST_JS)
    m = re.search(r"window\.KAI_PAGES=(\{.*?\});", jsd, re.S)
    assert m, "dist 外壳没有内联 KAI_PAGES，file:// 直开会没有导航"
    inlined = json.loads(m.group(1))
    assert len(inlined["entries"]) == len(_pages()["entries"])
    assert "entryCount" in jsd, "dist 外壳落后于正本，重跑 build_ui.py"


# ── 5. 判据本身要有牙（在临时仓里造坏样本） ────────────────────────

def _make_repo(tmp_path, entries, nav, retired=None, shell=True, js_extra=""):
    root = tmp_path
    os.makedirs(os.path.join(root, "ui", "dist"))
    data = {"version": 2, "entries": entries, "nav": nav}
    with open(os.path.join(root, "ui", "pages.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    with open(os.path.join(root, "ui", "kai-ui.js"), "w", encoding="utf-8") as fh:
        fh.write("var entryCount = (PAGES.entries || []).length;\n"
                 "'<nav class=\"kai-entries\" aria-label=\"页面入口 ' + entryCount + ' 条\">'"
                 + js_extra)
    if shell:
        with open(os.path.join(root, "ui", "dist", "structure-entry.html"), "w",
                  encoding="utf-8") as fh:
            fh.write('<iframe src="../../kai-mode-structure-flow.html"></iframe>'
                     "python scripts/build_kai_mode_map.py")
    for name, text in (retired or {}).items():
        p = os.path.join(root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
    for e in entries:
        if not re.match(r"^https?://", e["href"]):
            p = os.path.join(root, e["href"])
            if not os.path.exists(p):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "w", encoding="utf-8").write("<html></html>")
    return root


GOOD_ENTRIES = [{"id": "manual", "label": "手册", "href": "ui/dist/structure-entry.html"},
                {"id": "structure", "label": "结构", "href": "ui/dist/structure-entry.html"}]
GOOD_NAV = [{"group": "g", "items": [{"id": "structure", "file": "ui/dist/structure-entry.html",
                                      "label": "结构"}]}]


def test_detects_split_entry(tmp_path):
    root = _make_repo(tmp_path, GOOD_ENTRIES, [{"group": "g", "items": [
        {"id": "structure", "file": "http://127.0.0.1:3425/a/x/", "label": "结构"}]}])
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "入口口径不一" in detail


def test_detects_retired_page_still_in_nav(tmp_path):
    retired = {"old.html": '<html><head><meta name="kai-retired" content="x"></head></html>'}
    entries = [{"id": "manual", "label": "m", "href": "old.html"}]
    nav = [{"group": "g", "items": [{"id": "manual", "file": "old.html", "label": "m"}]}]
    root = _make_repo(tmp_path, entries, nav, retired=retired)
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "退役页仍在导航" in detail


def test_detects_missing_structure_shell(tmp_path):
    entries = [{"id": "structure", "label": "结构", "href": "gone.html"}]
    root = _make_repo(tmp_path, entries, [], shell=False)
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "gone.html" in detail


def test_detects_shell_that_does_not_point_at_snapshot(tmp_path):
    entries = [{"id": "structure", "label": "结构", "href": "ui/dist/structure-entry.html"}]
    root = _make_repo(tmp_path, entries, [], shell=False)
    shell = os.path.join(str(root), "ui", "dist", "structure-entry.html")
    with open(shell, "w", encoding="utf-8") as fh:
        fh.write("<html><body>这里什么都没有</body></html>")
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "没有指向现场快照" in detail


def test_detects_hardcoded_entry_label(tmp_path):
    root = _make_repo(tmp_path, GOOD_ENTRIES, GOOD_NAV,
                      js_extra="\n// '<nav class=\"kai-entries\" aria-label=\"四入口\">'")
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "写死" in detail


def test_detects_deleted_duplicate_page(tmp_path):
    root = _make_repo(tmp_path, GOOD_ENTRIES, GOOD_NAV)
    status, detail = cu.chk_ui_registry(str(root))
    assert status == "fail" and "物理删除" in detail
