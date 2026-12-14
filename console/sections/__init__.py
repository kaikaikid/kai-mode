"""分区插槽：每个分区一个文件，互不重叠。

协议：模块导出 ID（锚点用，英文小写）、LABEL（分区名，中文）、render(ctx) -> str。
ctx = {"facts": <console.facts.read_facts 的返回值>, "root": <仓库根>}。
外壳（console/shell.py）按 REGISTRY 顺序出标签页，只负责切换，不碰分区内容。

四个分区各归其票：manual=T13、board=T14、memory=T15、doctor=T16。
公共层（降级、键盘可达、窄屏）在 T17 统一收口，分区里不自造冲突样式。
"""

from . import board, doctor, manual, memory

REGISTRY = (manual, board, memory, doctor)

__all__ = ["REGISTRY", "manual", "board", "memory", "doctor"]
