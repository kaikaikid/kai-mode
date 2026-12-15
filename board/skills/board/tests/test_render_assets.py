# -*- coding: utf-8 -*-
"""CSS / JS 源文件拆分的护栏（标准库 unittest，pytest 也能收集）。

背景：render.py 曾把 353 行 CSS 与 184 行 JS 当字符串常量埋在源码里，
改一个色值要滚过整页 Python。已拆成 boarddata/assets/render.css 与 render.js。
这里钉住四件事，防止慢慢回流：

1. 源码里不许再出现大段字符串常量（AST 判据，单一字符串常量 ≤ 30 行）；
2. 产物契约不变：index.html 自包含，`<style>` / `<script>` 内联、无外链；
3. render.py 的行数预算（拆完之后留出余量再涨就该再拆）；
4. 缺 assets 时硬失败——不回退内置拷贝，避免两份真相。
"""
import ast
import os
import re as _re
import sys
import unittest

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SKILL_ROOT not in sys.path:
    sys.path.insert(0, SKILL_ROOT)

from boarddata import render  # noqa: E402

RENDER_PY = os.path.join(SKILL_ROOT, "boarddata", "render.py")
ASSETS_DIR = os.path.join(SKILL_ROOT, "boarddata", "assets")

MAX_STRING_LINES = 30      # 单一字符串常量允许的最大行数
MAX_RENDER_LINES = 1400    # render.py 行数预算


def _cfg():
    return {"name": "t", "title": "T", "output": {"root": "boards"},
            "stages": [{"key": "flying", "label": "施工中"},
                       {"key": "hold", "label": "挡住"},
                       {"key": "to_ship", "label": "待发货"},
                       {"key": "review", "label": "审查"},
                       {"key": "queued", "label": "排队"}],
            "off_chain_stages": [], "stage_rules": {}, "summary": {},
            "view": {}, "repo": ""}


def _payload():
    return {"name": "t", "title": "T", "subtitle": "",
            "generated_at": "2026-11-01T10:00:00", "run_id": "r1",
            "kpi": render.compute_kpi([]), "all_open": [], "flights": [],
            "degraded": [], "trend": [], "milestones": [], "handoffs": [],
            "sources": {}, "runtime": {}, "blocked": [], "counts": {},
            "schedules": [], "urgent": {}, "coding": {}, "direction": "",
            "stage_chain": ""}


class TestSourceShape(unittest.TestCase):
    def test_no_giant_string_literals(self):
        """CSS / JS 回流成字符串常量时这里先红（不要靠人肉 review 发现）。"""
        with open(RENDER_PY, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=RENDER_PY)
        offenders = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                n = node.value.count("\n") + 1
                if n > MAX_STRING_LINES:
                    offenders.append((getattr(node, "lineno", 0), n))
        self.assertEqual(offenders, [],
                         "render.py 出现超长字符串常量（行号, 行数）：%r；"
                         "样式/脚本请放 boarddata/assets/" % offenders)

    def test_render_py_line_budget(self):
        with open(RENDER_PY, encoding="utf-8") as f:
            lines = f.read().count("\n") + 1
        self.assertLessEqual(lines, MAX_RENDER_LINES,
                             "render.py 已 %d 行，超出 %d 行预算，继续拆渲染函数"
                             % (lines, MAX_RENDER_LINES))


class TestAssetsWiring(unittest.TestCase):
    def test_asset_files_exist_and_nonempty(self):
        for name in ("render.css", "render.js"):
            path = os.path.join(ASSETS_DIR, name)
            self.assertTrue(os.path.isfile(path), "缺少 %s" % path)
            self.assertGreater(os.path.getsize(path), 1024, "%s 小得可疑" % path)

    def test_constants_come_from_files(self):
        """常量必须由文件内容拼成（+1 个前导换行），否则 assets 成了死文件。

        CSS 是两段拼接：tokens.css（令牌）+ render.css（题材皮肤），顺序不可颠倒。
        """
        def body(name):
            with open(os.path.join(ASSETS_DIR, name), encoding="utf-8") as f:
                return "\n" + f.read()

        self.assertEqual(render.CSS, body("tokens.css") + body("render.css"),
                         "render.CSS 与 assets/tokens.css + assets/render.css 不一致")
        self.assertEqual(render.JS, body("render.js"),
                         "render.JS 与 assets/render.js 不一致")

    def test_missing_asset_fails_hard(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            render._asset("does-not-exist.css")
        self.assertIn("does-not-exist.css", str(ctx.exception))


class TestOutputContract(unittest.TestCase):
    def setUp(self):
        self.html = render.render_html(_payload(), _cfg())

    def test_inlines_style_and_script(self):
        self.assertIn("<style>", self.html)
        self.assertIn("<script>", self.html)
        self.assertGreater(len(self.html), 30000)
        # 内联意味着样式/脚本内容真的在页面里，而不是留个引用。
        # 令牌必须落进产物（:root { ... }），否则整页 var(--x) 全部失配、版式裸奔。
        self.assertGreaterEqual(len(_re.findall(r":\s*root\s*\{", self.html)), 1)
        self.assertIn("document", self.html)

    def test_no_dangling_tokens(self):
        """产物里每个 var(--x) 都必须有定义。

        背景：render.css 曾在口径清理时被删掉整段 :root 令牌块、同时把旧令牌改名成
        主站令牌，结果产物 29 个 var() 一个都解析不出来——测试只看 ":root{" 字面量
        没抓到（源里残留的是注释），页面却是真的破相。这里按引用面钉死。
        """
        used = set(_re.findall(r"var\((--[a-z0-9-]+)", self.html))
        defined = set(_re.findall(r"(--[a-z0-9-]+)\s*:", self.html))
        self.assertTrue(used, "产物没有任何 var(--x) 引用，样式显然没进来")
        self.assertEqual(sorted(used - defined), [],
                         "产物存在悬空令牌引用：%s" % sorted(used - defined))

    def test_tokens_derived_from_single_source(self):
        """assets/tokens.css 是 ui/tokens.css 的逐字副本，值不许漂移。

        board 是独立插件（随插件分发，运行时没有仓根 ui/），产物又必须自包含，
        所以只能在插件内带一份派生副本；用这条断言把「副本 = 正本」钉住。
        """
        # SKILL_ROOT = 仓根/board/skills/board → 上三级到仓根
        repo_root = os.path.normpath(os.path.join(SKILL_ROOT, "..", "..", ".."))
        src = os.path.join(repo_root, "ui", "tokens.css")
        if not os.path.isfile(src):
            self.skipTest("非仓内运行，缺 ui/tokens.css（插件独立分发场景）")
        with open(src, encoding="utf-8") as f:
            canon = dict(_re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", f.read()))
        with open(os.path.join(ASSETS_DIR, "tokens.css"), encoding="utf-8") as f:
            local = dict(_re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", f.read()))
        drift = {k: (canon.get(k), v) for k, v in local.items()
                 if k not in canon or canon[k].strip() != v.strip()}
        self.assertEqual(drift, {}, "tokens.css 与 ui/tokens.css 漂移，请跑 scripts/sync_board_tokens.py")

    def test_no_external_assets(self):
        lowered = self.html.lower()
        for bad in (".css\"", ".css'", ".js\"", ".js'", "assets/render"):
            self.assertNotIn(bad, lowered,
                             "产物出现外链或资源路径 %r，单文件自包含被破坏" % bad)
        self.assertNotIn("<link", lowered)
        self.assertNotIn("cdn.", lowered)


if __name__ == "__main__":
    unittest.main()
