#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""中控台单文件产物的单测（T12）。

钉五件事：
  1. 产物是单文件：无外链 css/js、无相对路径资源，tokens 与外壳脚本内联；
  2. 外壳归统一壳：data-kai-shell 在、分区切换与主题由 kai-ui.js 提供，页面不自造顶栏；
  3. 四分区插槽齐：manual/board/memory/doctor 各一个 pane，且各分区文件独立可换；
  4. 首页齐活：全景 SVG（真图判据过）、四个大数字、一句建议、API 绝对地址；
  5. 事实不填零：数字取不到就给「本项不提供」，构建幂等，--check 能识别过期产物。
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts"))
sys.path.insert(0, os.path.join(REPO, "ui"))
sys.path.insert(0, REPO)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


build_ui = _load("build_ui", os.path.join(REPO, "scripts", "build_ui.py"))
figures = _load("figures", os.path.join(REPO, "ui", "figures.py"))
build_console = _load("build_console", os.path.join(REPO, "scripts", "build_console.py"))


def _html():
    return build_console.render(REPO)


def _strip_comments(html):
    """去掉 HTML 与 JS 注释：注释里写用法示例（<script src=…>）不算外链。"""
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    return re.sub(r"/\*.*?\*/", "", html, flags=re.S)


def test_single_file_no_external_assets():
    """单文件：不许外链 css/js，也不许相对路径取样式或脚本。"""
    html = _strip_comments(_html())
    assert "<link " not in html, "产物里不许出现外链 link"
    assert not re.search(r'<script[^>]+src=', html), "产物里不许外链脚本"
    assert "--fs-screen-title" in html, "tokens.css 应内联进产物"
    assert "KAI_UI" in html, "kai-ui.js 应内联进产物"


def test_shell_is_unified():
    """外壳归统一壳：宿主挂点 + 分区切换条由外壳提供。"""
    html = _html()
    assert 'data-kai-shell' in html and 'data-kai-active="console"' in html
    assert 'class="kai-tabs kc-bar"' in html, "分区切换条应由外壳统一出，不在分区里手写"
    # 分区里不许再自造顶栏：kai-ui.js 源码里出现类名不算手写，所以只查 pane 区域
    for sec in ("manual", "board", "memory", "doctor"):
        pane = html.split('id="pane-%s"' % sec, 1)[1].split("</section>", 1)[0]
        assert "kai-topbar" not in pane and "kai-sidebar" not in pane, \
            "分区 %s 自造了外壳（顶栏/侧栏）" % sec


def test_four_section_slots():
    """四分区插槽齐，且每个分区文件各自独立。"""
    html = _html()
    for sec in ("manual", "board", "memory", "doctor"):
        assert 'id="pane-%s"' % sec in html, "缺分区插槽：%s" % sec
        assert 'data-pane="%s"' % sec in html, "缺分区标签：%s" % sec
    from console import sections  # noqa: PLC0415 - 需先注入 sys.path

    assert [m.ID for m in sections.REGISTRY] == ["manual", "board", "memory", "doctor"]
    for mod in sections.REGISTRY:
        path = os.path.join(REPO, "console", "sections", mod.ID + ".py")
        assert os.path.exists(path), "分区须独立成文件：%s" % path
        assert callable(mod.render)


def test_home_has_figure_stats_and_advice():
    """首页：真图判据过 + 四个数字 + 一句建议。"""
    html = _html()
    home = html.split('id="pane-home"', 1)[1].split('id="pane-manual"', 1)[0]
    assert "<svg" in home, "首页要有一屏全景图"
    assert home.count('class="kai-card kai-stat"') == 4, "首页四个大数字"
    assert figures.theme_safe_errors(home) == [], "图元颜色只许 currentColor 与 var(--token)"
    assert "下一步建议" in home
    # 四个数字的正本口径都写进页面，便于核对
    for src in ("registry.json", "doctorlib", "board.json"):
        assert src in home, "数字要标来源：%s" % src


def test_api_uses_absolute_address():
    """取数一律走聚合服务绝对地址，不用相对路径。"""
    html = _html()
    assert 'http://127.0.0.1:8892' in html
    assert 'name="kai-api" content="http://127.0.0.1:8892"' in html
    assert not re.search(r'fetch\(\s*["\']/', html), "不许 fetch 相对路径"


def test_no_retired_color_or_hardcoded_size():
    """产物零退役色值、零写死字号：与页面门禁同一把尺子。"""
    html = _html()
    hits = {}
    for chunk in re.findall(r"<style>(.*?)</style>", html, re.S):
        for key, n in build_ui.scan_text(chunk).items():
            hits[key] = hits.get(key, 0) + n
    assert not hits, "产物里出现退役色值：%r" % hits
    # 页面级补充样式只许布局：字号一律走 --fs-* 令牌（tokens.css 本体是设计系统，不在此列）
    from console import shell as console_shell  # noqa: PLC0415

    token_size = re.compile(r"^var\(--fs-[a-z0-9-]+\)$")
    for value in re.findall(r"font-size\s*:\s*([^;}]+)", console_shell.PAGE_CSS):
        value = value.strip()
        assert token_size.match(value), "页面级样式字号没用令牌：font-size: %s" % value
    # 页面级样式块不许出现色值字面量（含十六进制与 rgb/rgba）
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(", console_shell.PAGE_CSS), \
        "页面级样式不许写死颜色"


def test_missing_fact_says_so_instead_of_zero():
    """取不到就给「本项不提供」，不填 0。"""
    from console import home  # noqa: PLC0415

    ctx = {"facts": {
        "skills": {"value": 42, "source": "registry.json", "unit": "条"},
        "plugins": {"value": None, "source": "registry.json", "reason": "正本不在"},
        "checks": {"value": 58, "source": "scripts/doctorlib/__init__.py", "unit": "项"},
        "flights": {"value": None, "source": "boards/kai-mode/board.json", "reason": "看板数据不在库里"},
        "snapshot_at": "",
    }}
    out = home.stat_cards(ctx)
    assert "本项不提供" in out and "正本不在" in out
    assert ">0<" not in out, "缺数据不许显示 0"
    assert "看板数据取不到" in home.advice(ctx)


def test_build_is_idempotent_and_check_detects_stale(tmp_path):
    """同一份事实快照重复构建字节一致；产物指纹对不上源码则 --check 报过期。"""
    from console import facts as F  # noqa: PLC0415 - 需先注入 sys.path
    from console import shell  # noqa: PLC0415

    # 幂等：钉同一份快照，绕开「正本每刷一次数字就动」的干扰。
    ctx = {"facts": F.read_facts(REPO), "root": REPO}
    first = shell.build_document(REPO, ctx)
    second = shell.build_document(REPO, ctx)
    assert first == second, "同一份事实快照两次构建应字节一致"

    out = tmp_path / "kai-console.html"
    assert build_console.main(["--out", str(out), "--quiet"]) in (0, 2)
    assert build_console.main(["--out", str(out), "--check"]) in (0, 2)

    # 过期：把产物里的源码指纹改成对不上的值，等同「改了源码没重跑构建」。
    fresh = out.read_text(encoding="utf-8")
    stale = re.sub(r'<meta name="kai-build-digest" content="[0-9a-f]{16}">',
                   '<meta name="kai-build-digest" content="0000000000000000">', fresh, count=1)
    assert stale != fresh
    out.write_text(stale, encoding="utf-8")
    assert build_console.main(["--out", str(out), "--check"]) == 1


def test_committed_artifact_is_fresh():
    """仓里那份产物必须由当前源码生成：改了 console/ 或 ui/ 没重跑构建，这里就红。

    比的是源码指纹，不是全文字节：正本数据自己会动（看板 10 分钟一刷、体检读数带缓存），
    逐字节比会把「数据刷新」误判成「产物过期」；代码改没改由指纹管，数据新不新由数据自己的
    判据管（doctor 的 ui/text-debt 检查 + 看板 refresh_if_dirty）。
    """
    from console import shell  # noqa: PLC0415 - 需先注入 sys.path

    path = os.path.join(REPO, "console", "dist", "kai-console.html")
    assert os.path.exists(path), "产物未提交：%s" % path
    with open(path, encoding="utf-8", newline="") as fh:
        head = fh.read(4000)
    found = re.search(r'<meta name="kai-build-digest" content="([0-9a-f]{16})">', head)
    assert found, "产物没写源码指纹（kai-build-digest），重跑 python scripts/build_console.py"
    now = shell.source_digest(REPO)
    assert found.group(1) == now, (
        "产物已过期（产物指纹 %s，当前源码 %s），重跑 python scripts/build_console.py"
        % (found.group(1), now))


