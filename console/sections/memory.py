"""记忆分区（T15 填充内容）：五端口拓扑 SVG + bank 条数/模型/GPU/休眠 + 可逆动作。

T12 只立骨架：分区容器、锚点、渲染协议。写动作在 T15 才接，且须走 T9 令牌与二次确认。
"""

ID = "memory"
LABEL = "记忆"


def render(ctx):
    return """
<section class="kc-pane" id="pane-memory" role="tabpanel" aria-labelledby="tab-memory" tabindex="0">
  <div class="kai-card kai-card--plain">
    <span class="kai-chip">T15</span>
    <p class="kai-label">记忆分区骨架已就位：五端口拓扑与 bank 读数在本票填充，服务不可达给一句话命令。</p>
  </div>
</section>"""
