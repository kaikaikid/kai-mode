#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T5 门禁扩色的单测：退役色（含 rgba 形态与看板皮肤色）＋ 字号尺度守令牌。

覆盖四件事：
  1. BANNED / BANNED_RGB 覆盖 rgba 形态与看板皮肤色，且大小写不敏感；
  2. 页面自建 CSS 在 body/h1/h2 上写死字号会被判违规，引 --fs-* 令牌则放行；
  3. 手写正本 manual/assets/manual.css 零写死字号；
  4. ui-scale 判据已注册，且实仓不超基线。
"""

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_ui  # noqa: E402
from doctorlib import CHECKS  # noqa: E402
from doctorlib import checks_ui  # noqa: E402


def _style_blocks(html: str):
    return re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)


# ── 1. 退役色：hex / rgba / 大小写 ────────────────────────────────

def test_banned_covers_board_skin_colors():
    assert "#eda283" in build_ui.BANNED
    assert "#8f4325" in build_ui.BANNED


def test_banned_rgb_covers_retired_accent():
    assert (217, 119, 87) in build_ui.BANNED_RGB
    assert (250, 249, 245) in build_ui.BANNED_RGB
    assert (20, 20, 19) in build_ui.BANNED_RGB


def test_scan_text_catches_rgba_with_spaces_and_alpha():
    hits = build_ui.scan_text("box-shadow:0 0 12px rgba(217, 119, 87, .45);")
    assert hits.get("rgb(217,119,87)") == 1


def test_scan_text_catches_rgb_form_too():
    hits = build_ui.scan_text("background:rgb(20,20,19)")
    assert hits.get("rgb(20,20,19)") == 1


def test_scan_text_is_case_insensitive_for_hex():
    hits = build_ui.scan_text("--accent-hover:#EDA283;")
    assert hits.get("#eda283") == 1


def test_scan_text_ignores_alias_layer_ink_triple():
    # 别名层正本墨色是 (20,19,16)，不是退役的 (20,20,19)
    assert build_ui.scan_text("--ink-72: rgba(20, 19, 16, .72);") == {}


# ── 2. 字号尺度 ──────────────────────────────────────────────────

def test_literal_font_size_on_body_is_flagged():
    bad = build_ui.ui_scale_violations("body { font-size: 16px; }")
    assert len(bad) == 1 and "font-size: 16px" in bad[0]


def test_font_shorthand_with_literal_size_is_flagged():
    bad = build_ui.ui_scale_violations("body { font: 16px/1.75 var(--font); }")
    assert len(bad) == 1


def test_token_font_size_passes():
    assert build_ui.ui_scale_violations("body { font-size: var(--fs-read); }") == []
    assert build_ui.ui_scale_violations("h1 { font-size: var(--fs-doc-title); }") == []
    assert build_ui.ui_scale_violations("body { font: var(--fs-read)/var(--lh-read) var(--font); }") == []


def test_descendant_selector_override_is_flagged():
    bad = build_ui.ui_scale_violations(".nav-group h2 { font-size: 11px; }")
    assert len(bad) == 1


def test_pseudo_element_is_also_a_target():
    # 零容忍口径：判据覆盖全部 font-size，不再按选择器白名单放行伪元素
    assert len(build_ui.ui_scale_violations("h1::before { font-size: 12px; }")) == 1


def test_non_target_selector_is_also_flagged():
    # 同上：非目标选择器里的写死字号同样判违规
    assert len(build_ui.ui_scale_violations(".lede { font-size: 18px; }")) == 1


# ── 3. 手写正本零写死 ────────────────────────────────────────────

def test_manual_css_has_no_literal_scale_on_hosts():
    css = (ROOT / "manual" / "assets" / "manual.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert build_ui.ui_scale_violations(css) == []


def test_manual_css_pulls_scale_tokens_from_tokens_css():
    tokens = (ROOT / "ui" / "tokens.css").read_text(encoding="utf-8")
    for name in ("--fs-read", "--lh-read", "--fs-doc-title", "--fs-doc-h2"):
        assert name + ":" in tokens, name


# ── 4. 判据注册与实仓实测 ────────────────────────────────────────

def test_ui_scale_check_is_registered():
    ids = [cid for cid, _title, _fn in CHECKS]
    assert "ui-scale" in ids


def test_repo_pages_do_not_exceed_scale_baseline():
    # 与 checks_ui 同口径：走 _ui_scan，豁免件由判据显式分流并单独计账，此处只验进红账的那部分
    rows, _exempt = checks_ui._ui_scan(build_ui, str(ROOT))
    total = sum(len(r["scale"]) for _rel, r in rows)
    assert total <= checks_ui.UI_SCALE_BASELINE


def test_repo_pages_hold_zero_retired_colors():
    rows, _exempt = checks_ui._ui_scan(build_ui, str(ROOT))
    total = sum(len(r["color"]) for _rel, r in rows)
    assert total == 0


def test_exempt_artifacts_are_explicit_not_whole_site():
    # 豁免必须是显式白名单，且不得把本站主力页面整页豁免
    _rows, exempt = checks_ui._ui_scan(build_ui, str(ROOT))
    exempted = {rel for rel, _r, _why in exempt}
    banned = {"workbench/dist/index.html", "console/dist/kai-console.html", "manual/index.html"}
    assert not (exempted & banned), "主力页面不得整页豁免：%s" % (exempted & banned)


def test_ui_scale_check_passes_on_repo():
    status, detail = checks_ui.chk_ui_scale(str(ROOT))
    assert status == "ok", detail
