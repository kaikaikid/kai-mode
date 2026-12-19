"""scripts/text-debt.py 的 pytest 覆盖。

覆盖点：
1. 正常文件：bytes / lines 计数正确；
2. 显式路径缺件：如实登记 status=missing，bytes/lines 为 None（不用零值兜底）；
3. 底账阶段 opens / tier 恒为 None（第 2.5／2 步才回填）；
4. 输出按 path 排序稳定。
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPT = os.path.join(os.path.dirname(_HERE), "text-debt.py")


def _load():
    spec = importlib.util.spec_from_file_location("text_debt", _SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["text_debt"] = mod
    spec.loader.exec_module(mod)
    return mod


td = _load()


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _make_repo(tmp_path) -> str:
    root = str(tmp_path)
    _write(os.path.join(root, "skills", ".retired", "paladin", "SKILL.md"), "# paladin\n正文\n")
    _write(os.path.join(root, "apps", "skills", "board", "SKILL.md"), "# board\n")
    _write(os.path.join(root, "docs", "adr", "0001-x.md"), "# ADR\n一\n二\n")
    _write(os.path.join(root, "README.md"), "# 根文档\n")
    _write(os.path.join(root, "jobs", "text-debt-monthly.json"), "{}\n")
    # 不该被收进来的噪音
    _write(os.path.join(root, "docs", "note.txt"), "ignore\n")
    _write(os.path.join(root, "temp", "scratch.md"), "# 中间产物\n")
    return root


def test_inventory_counts_bytes_and_lines(tmp_path):
    root = _make_repo(tmp_path)
    entries = td.collect(root)
    by_path = {e["path"]: e for e in entries}

    readme = by_path["README.md"]
    assert readme["status"] == "present"
    assert readme["bytes"] == len("# 根文档\n".encode("utf-8"))
    assert readme["lines"] == 1

    adr = by_path["docs/adr/0001-x.md"]
    assert adr["lines"] == 3


def test_scope_covers_both_skill_layouts(tmp_path):
    root = _make_repo(tmp_path)
    paths = {e["path"] for e in td.collect(root)}
    assert "skills/.retired/paladin/SKILL.md" in paths
    # 下面的 apps/skills 是 _make_repo(tmp_path) 在临时仓里铺的应用层布局夹具路径
    # （*/skills/** 盘点面须覆盖 apps/skills/），与本体 skills/ 同口径进盘点面。
    assert "apps/skills/board/SKILL.md" in paths
    assert "jobs/text-debt-monthly.json" in paths


def test_scope_excludes_noise(tmp_path):
    root = _make_repo(tmp_path)
    paths = {e["path"] for e in td.collect(root)}
    assert "docs/note.txt" not in paths       # 非 .md
    assert "temp/scratch.md" not in paths     # 中间产物目录


def test_missing_path_is_registered_as_missing(tmp_path):
    root = _make_repo(tmp_path)
    entries = td.collect(root, ["docs/不存在.md"])
    missing = [e for e in entries if e["status"] == "missing"]
    assert len(missing) == 1
    assert missing[0]["path"] == "docs/不存在.md"
    # 关键：缺件不许用零值兜底
    assert missing[0]["bytes"] is None
    assert missing[0]["lines"] is None


def test_opens_and_tier_are_null_in_inventory(tmp_path):
    root = _make_repo(tmp_path)
    for e in td.collect(root):
        assert e["opens"] is None
        assert e["tier"] is None


def test_output_sorted_by_path(tmp_path):
    root = _make_repo(tmp_path)
    paths = [e["path"] for e in td.collect(root)]
    assert paths == sorted(paths)


def test_cli_writes_jsonl(tmp_path, capsys):
    root = _make_repo(tmp_path)
    out = os.path.join(root, "out", "ledger.jsonl")
    rc = td.main(["inventory", "--repo", root, "--out", out])
    assert rc == 0
    lines = open(out, encoding="utf-8").read().splitlines()
    assert lines, "底账不应为空"
    rows = [json.loads(l) for l in lines]
    assert all({"path", "bytes", "lines", "opens", "tier", "status"} <= set(r) for r in rows)
    assert "底账：" in capsys.readouterr().err


def test_cli_bad_repo(tmp_path):
    rc = td.main(["inventory", "--repo", str(tmp_path / "nope")])
    assert rc == 2
