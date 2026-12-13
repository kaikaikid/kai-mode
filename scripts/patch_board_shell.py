#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给看板渲染源（board/skills/board/boarddata/render.py）接入统一外壳。

为什么改源而不是改产物：boards/kai-mode/index.html 由 refresh 链按分钟重渲，
手改产物会被覆盖。这里在 render.py 的 build_output_files 里加一道包装，
产物每次重渲都带统一外壳；外壳构建器按文件路径动态加载 scripts/build_ui.py，
不污染 board skill 的 sys.path；包装失败时原样返回旧模板，保证看板始终可用。

幂等：已注入则直接报告。
"""

from __future__ import annotations

import io
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "board", "skills", "board", "boarddata", "render.py")

MARK = "def _wrap_kai_shell("

HELPER = '''

# ---------------------------------------------------------------------------
# kai-mode 统一外壳（生成期注入，勿手改；见 scripts/build_manual.py / build_ui.py）
# ---------------------------------------------------------------------------
def _wrap_kai_shell(html_text: str) -> str:
    """把人读面包进统一外壳（顶栏 + 侧栏 + 翻页 + 主题）。

    失败一律原样返回：看板可用性优先于样式一致性。
    """
    try:
        import importlib.util
        import re as _re
        import sys as _sys

        here = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.normpath(os.path.join(here, "..", "..", "..", ".."))
        ui_py = os.path.join(repo_root, "scripts", "build_ui.py")
        if not os.path.exists(ui_py):
            return html_text
        mod = _sys.modules.get("kai_build_ui")
        if mod is None:
            spec = importlib.util.spec_from_file_location("kai_build_ui", ui_py)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _sys.modules["kai_build_ui"] = mod

        body_m = _re.search(r"<body[^>]*>(.*?)</body>", html_text, _re.S | _re.I)
        if not body_m:
            return html_text
        head_m = _re.search(r"<head[^>]*>(.*?)</head>", html_text, _re.S | _re.I)
        head_html = head_m.group(1) if head_m else ""
        inner = body_m.group(1)

        scripts = _re.findall(r"<script\\b[^>]*>.*?</script>", inner, _re.S | _re.I)
        inner = _re.sub(r"<script\\b[^>]*>.*?</script>", "", inner, flags=_re.S | _re.I).strip()
        styles = _re.findall(r"<style[^>]*>.*?</style>", head_html, _re.S | _re.I)
        # 看板产物自包含：只搬 <style>，其余头部（title/meta/图标）由外壳提供
        head_extra = '<meta name="kai-base" content="../../">\\n' + "\\n".join(styles)
        return mod.document("kai-mode · 任务看板", "board", inner,
                            head_extra=head_extra, tail="\\n".join(scripts))
    except Exception:
        return html_text
'''

CALL_OLD = "html_text = render_html(payload, cfg).encode(\"utf-8\")"
CALL_NEW = "html_text = _wrap_kai_shell(render_html(payload, cfg)).encode(\"utf-8\")"


def main() -> int:
    src = io.open(TARGET, encoding="utf-8").read()
    if MARK in src and CALL_NEW in src:
        print("已注入过，跳过：" + os.path.relpath(TARGET, ROOT))
        return 0
    if CALL_OLD not in src:
        print("未找到落盘调用点，需人工确认：" + CALL_OLD)
        return 1

    shutil.copy2(TARGET, TARGET + ".preshell.bak")
    src = src.replace(CALL_OLD, CALL_NEW, 1)
    if MARK not in src:
        src = src.rstrip("\n") + "\n" + HELPER
    io.open(TARGET, "w", encoding="utf-8", newline="\n").write(src)
    print("已注入统一外壳包装：" + os.path.relpath(TARGET, ROOT))
    print("备份：" + os.path.relpath(TARGET + ".preshell.bak", ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
