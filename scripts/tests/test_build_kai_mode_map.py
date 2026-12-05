# -*- coding: utf-8 -*-
"""结构页生成器（scripts/build_kai_mode_map.py）的测试。

覆盖三件事：
  1. 默认仓根由脚本位置推导，不写死机器路径（入仓后换机器可跑）；
  2. 源码里没有盘符硬编码；
  3. 实跑一次 collect + render：源文件台账有量、ADR 索引件 README.md 不被当成 ADR。
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "scripts" / "build_kai_mode_map.py"


def _mod():
    spec = importlib.util.spec_from_file_location("build_kai_mode_map", SPEC)
    m = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def mod():
    return _mod()


@pytest.fixture(scope="module")
def data(mod):
    # doctor=False：不跑长门禁，只跑源文件采集（~1s）
    return mod.collect(str(ROOT), False)


def test_default_repo_is_repo_root(mod):
    assert Path(mod.REPO_DEFAULT).resolve() == ROOT


def test_default_out_under_repo_root(mod):
    out = Path(mod.OUT_DEFAULT).resolve()
    assert out.parent == ROOT
    assert out.name.endswith(".html")


def test_no_drive_hardcode_in_source():
    src = SPEC.read_text(encoding="utf-8")
    # 盘符路径出现在字符串/注释里都算硬编码；用法示例里的占位路径不改的话会误伤换机器
    hits = [ln.strip() for ln in src.splitlines() if re.search(r"[A-Za-z]:\\", ln)]
    assert not hits, f"源码含盘符硬编码：{hits[:3]}"


def test_collect_tracks_sources(mod, data):
    # 台账在 SOURCES 里逐项追加；21 份源文件是当前口径，留余量防口径微调
    assert len(mod.SOURCES) - 1 >= 15
    assert data["version"]
    assert data["head"]


def test_adr_index_not_counted_as_adr(mod, data):
    adr = ROOT / "docs" / "adr"
    real = [p.name for p in adr.glob("*.md") if p.name != "README.md"]
    assert data["adr_count"] == len(real)
    assert data["adr_last"] != "README.md"


def test_render_smoke(mod, data, tmp_path):
    html_text = mod.render(data)
    assert "<html" in html_text[:300]
    # 页面必须自带「打开即校验源文件哈希」的自检逻辑与数据表
    assert "runCheck" in html_text
    assert html_text.count("<table") >= 5
    # 台账里读不到的项，页面必须显式标注而不是静默留空
    missing = [s for s in mod.SOURCES if s.get("sha") in (None, "«—»")]
    if missing:
        assert "«—»" in html_text
    out = tmp_path / "flow.html"
    out.write_text(html_text, encoding="utf-8")
    assert out.stat().st_size > 20000
