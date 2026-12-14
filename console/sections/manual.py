"""手册分区（T13 填充内容）：五组手册内容 + 每组一张 SVG + 图例 + 术语三级。

T12 只立骨架：分区容器、锚点、渲染协议。内容与事实数字在 T13 补齐。
"""

ID = "manual"
LABEL = "手册"


def render(ctx):
    return """
<section class="kc-pane" id="pane-manual" role="tabpanel" aria-labelledby="tab-manual" tabindex="0">
  <div class="kai-card kai-card--plain">
    <span class="kai-chip">T13</span>
    <p class="kai-label">手册分区骨架已就位：分区容器、锚点、图元与图例接口就绪，内容在本票填充。</p>
  </div>
</section>"""
