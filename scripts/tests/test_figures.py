#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图元库与真图判据的单测（T6）。

钉四件事：
  1. 六类图元齐、各有可数的 data-* 读数（节点/连线/箭头/徽章/泳道/图例条）；
  2. 颜色只走 currentColor 与 var(--token) —— 写死 hex / rgb / rgba 一律报错，
     浅深色因此自动跟随，不必两套图（截图比对在本仓不进 CI，靠这条等价约束）；
  3. 语义种类不越界、图例项与 data-legend-semantic-kind 一一对应；
  4. 真图判据能挂到任意页面 / 任意分区，卡片冒充图、图例缺项都判红。
"""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FIG_PATH = os.path.join(REPO, "ui", "figures.py")
sys.path.insert(0, os.path.join(REPO, "scripts"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, mod)
    spec.loader.exec_module(mod)
    return mod


fig = _load("kai_ui_figures_under_test", FIG_PATH)
from doctorlib import checks_page as cp  # noqa: E402


# ── 六类图元 ────────────────────────────────────────────────────────

def test_six_primitive_families_all_emit_readable_marks():
    svg = fig.demo_svg()
    assert svg.count("<svg") == 1
    assert svg.count('data-node-id="') >= 4          # 节点
    assert svg.count("data-edge-from=") >= 2         # 连线
    assert svg.count("<marker") >= 3                 # 箭头（emphasis/normal/faint）
    assert svg.count("data-badge-kind=") >= 1        # 状态徽章
    assert svg.count("data-swimlane-kind=") >= 2     # 泳道
    assert svg.count('data-legend-semantic-kind="') == len(fig.SEMANTIC_KINDS)   # 图例条


def test_node_edge_badge_lane_carry_their_own_ids():
    one = fig.node("n1", "脚本", "backend", 10, 20)
    assert 'data-node-id="n1"' in one and "semantic-sigil s-backend" in one
    e = fig.edge("a", "b", [(0, 0), (10, 10)], "写盘", "emphasis", 3)
    assert 'data-edge-from="a"' in e and 'data-edge-to="b"' in e
    assert 'data-edge-label="写盘"' in e and 'data-edge-key="3"' in e
    assert "marker-end=" in e
    assert 'data-badge-kind="backend"' in fig.badge("已绿", "backend", 0, 0)
    assert 'data-swimlane-kind="cloud"' in fig.swimlane("外部层", 0, 0, 100, 40, "cloud")


def test_unknown_semantic_kind_is_rejected():
    for call in (
        lambda: fig.node("n", "x", "rainbow", 0, 0),
        lambda: fig.badge("x", "rainbow", 0, 0),
        lambda: fig.swimlane("x", 0, 0, 1, 1, "rainbow"),
        lambda: fig.legend_item("rainbow", "x", 0, 0),
        lambda: fig.legend(kinds=["backend", "nope"]),
    ):
        with pytest.raises(ValueError):
            call()


def test_legend_kind_may_not_repeat():
    with pytest.raises(ValueError):
        fig.legend(kinds=["backend", "backend"])


# ── 颜色只认令牌（浅深色等价约束） ──────────────────────────────────

def test_primitive_output_passes_theme_safety():
    assert fig.theme_safe_errors(fig.demo_svg()) == []


def test_every_primitive_alone_is_theme_safe():
    samples = [
        fig.arrow_defs(),
        fig.node("n", "标签", "database", 1, 2),
        fig.edge("a", "b", [(0, 0), (3, 4)], "关系", "faint", 0),
        fig.badge("待办", "security", 1, 2),
        fig.swimlane("落盘层", 0, 0, 10, 10, "database"),
        fig.legend_item("cloud", "外部", 0, 0),
        fig.legend(),
    ]
    for s in samples:
        assert fig.theme_safe_errors(s) == [], s[:80]


@pytest.mark.parametrize("bad", [
    '<rect x="0" y="0" width="1" height="1" fill="#eda283"/>',
    '<rect fill="rgb(20,19,16)"/>',
    '<path stroke="rgba(217,119,87,.45)"/>',
    '<text style="fill:hsl(20,10%,40%)">x</text>',
    '<text style="color:#fff">x</text>',
])
def test_literal_colors_are_caught(bad):
    assert fig.theme_safe_errors(bad) != []


def test_allowed_slots_are_not_flagged():
    ok = ('<g fill="currentColor" stroke="var(--layer-3)" style="fill:currentColor">'
          '<rect fill="none"/><rect fill="url(#grid)"/></g>')
    assert fig.theme_safe_errors(ok) == []


# ── 真图判据可挂任意页面 / 分区 ─────────────────────────────────────

GOOD_SEG = fig.demo_svg()


def test_true_figure_passes_audit():
    assert cp.audit_figure(GOOD_SEG) == []


def test_css_cards_alone_are_not_a_figure():
    fake = '<div class="fnode">场景</div><div class="fnode">角色</div>'
    bad = cp.audit_figure(fake, min_nodes=1, min_legend=1)
    assert any("没有内联 <svg>" in b for b in bad)


def test_dark_theme_and_chinese_legend_title_are_required():
    seg = GOOD_SEG.replace('data-theme="dark"', "").replace(">图例</text>", ">Legend</text>")
    bad = cp.audit_figure(seg)
    assert any('data-theme="dark"' in b for b in bad)
    assert any("中文「图例」" in b for b in bad)


def test_legend_must_match_semantic_sigils_one_to_one():
    # 抹掉一种图例 ⇒ 图里用到却没点名，判红
    missing = GOOD_SEG.replace('data-legend-semantic-kind="database"',
                               'data-legend-semantic-kind="backend"')
    bad = cp.audit_figure(missing)
    assert any("重复" in b for b in bad)

    # 图例种类越界 ⇒ 判红
    unknown = GOOD_SEG.replace('data-legend-semantic-kind="database"',
                               'data-legend-semantic-kind="rainbow"')
    bad = cp.audit_figure(unknown)
    assert any("越界种类" in b for b in bad)


def test_segment_of_cuts_any_block_not_only_flow():
    html = ('<section class="flow" id="flow"><svg></svg>甲</section>'
            '<section class="mini" id="mini"><svg></svg>乙</section>')
    assert "甲" in cp.segment_of(html) and "乙" not in cp.segment_of(html)
    mini = cp.segment_of(html, r'<section[^>]*class="[^"]*\bmini\b[^"]*"[^>]*>')
    assert "乙" in mini and "甲" not in mini


def test_segment_of_survives_nested_same_tag():
    html = '<section class="flow"><div><section class="inner">内层</section></div>外层</section>'
    seg = cp.segment_of(html)
    assert "内层" in seg and "外层" in seg


def test_check_page_skips_when_page_absent(tmp_path):
    status, _detail = cp.enforce_figure_page(str(tmp_path), "no-such-page.html")
    assert status == "skip"


def test_check_page_reports_missing_section(tmp_path):
    page = tmp_path / "p.html"
    page.write_text("<html><body>只有正文</body></html>", encoding="utf-8")
    status, detail = cp.enforce_figure_page(str(tmp_path), "p.html")
    assert status == "fail" and "没有图区" in detail


def test_registered_targets_are_all_wellformed():
    for page, selector, min_nodes, min_legend, note in cp.FIGURE_TARGETS:
        assert page and selector and note
        assert min_nodes >= 1 and min_legend >= 1


def test_structure_page_in_repo_is_green():
    if not os.path.isfile(os.path.join(REPO, cp.PAGE_NAME)):
        pytest.skip("结构页还没生成，不适用")
    status, detail = cp.chk_structure_page(REPO)
    assert status == "ok", detail
