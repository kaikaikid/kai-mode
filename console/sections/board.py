"""看板分区（T14 填充内容）：流程 SVG + 卡点 + 里程碑 + 刷新按钮 + 数据年龄。

T12 只立骨架：分区容器、锚点、渲染协议。读数与刷新走 T10 的 /api/refresh 端点。
"""

ID = "board"
LABEL = "看板"


def render(ctx):
    return """
<section class="kc-pane" id="pane-board" role="tabpanel" aria-labelledby="tab-board" tabindex="0">
  <div class="kai-card kai-card--plain">
    <span class="kai-chip">T14</span>
    <p class="kai-label">看板分区骨架已就位：流程、卡点、里程碑与刷新入口在本票填充，读数对齐 board.json。</p>
  </div>
</section>"""
