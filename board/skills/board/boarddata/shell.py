# -*- coding: utf-8 -*-
"""看板人读面的统一外壳包装（由 render.py 拆出，见源文件行数预算）。

原来的问题：render.py 已经顶到 1400 行预算，再加静态资源与令牌拼接就要再拆。
这里只做一件事：把 render.py 产出的自包含 HTML 套上 kai-mode 顶栏/侧栏外壳。
失败一律原样返回——看板可用性优先于样式一致性。
"""
import os


# ---------------------------------------------------------------------------
# kai-mode 统一外壳（生成期注入，勿手改；见 scripts/build_manual.py / build_ui.py）
# ---------------------------------------------------------------------------
def wrap_kai_shell(html_text: str) -> str:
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

        scripts = _re.findall(r"<script\b[^>]*>.*?</script>", inner, _re.S | _re.I)
        inner = _re.sub(r"<script\b[^>]*>.*?</script>", "", inner, flags=_re.S | _re.I).strip()
        styles = _re.findall(r"<style[^>]*>.*?</style>", head_html, _re.S | _re.I)
        # 看板产物自包含：只搬 <style>，其余头部（title/meta/图标）由外壳提供
        head_extra = '<meta name="kai-base" content="../../">\n' + "\n".join(styles)
        return mod.document("kai-mode · 任务看板", "board", inner,
                            head_extra=head_extra, tail="\n".join(scripts))
    except Exception:
        return html_text
