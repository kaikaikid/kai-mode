"""体检分区（T16 填充内容）：门禁项按域分组 + 失败项人话解释 + 缓存时间。

T12 只立骨架：分区容器、锚点、渲染协议。读数走 T11 的 /api/doctor 缓存端点。
"""

ID = "doctor"
LABEL = "体检"


def render(ctx):
    return """
<section class="kc-pane" id="pane-doctor" role="tabpanel" aria-labelledby="tab-doctor" tabindex="0">
  <div class="kai-card kai-card--plain">
    <span class="kai-chip">T16</span>
    <p class="kai-label">体检分区骨架已就位：门禁项分组与失败项解释在本票填充，标注不含技能自带测试。</p>
  </div>
</section>"""
