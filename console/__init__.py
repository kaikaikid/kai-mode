"""kai-mode 中控台（单文件产物）。

构建入口在 scripts/build_console.py；本包只做内容组装。

分区协议：console/sections/<name>.py 各导出 render(ctx) -> str，返回该分区 HTML 片段。
四个分区文件互不重叠，可独立填充（T13 手册 / T14 看板 / T15 记忆 / T16 体检）。
公共层（外壳、降级、无障碍）在 console/shell.py，由 T17 统一收口。

所有事实数字只在构建期从正本读（console/facts.py），页面不手写数字。
运行时取数一律走聚合服务绝对地址（http://127.0.0.1:8892），不直连 8891/8791。
"""

__all__ = ["facts", "shell", "home", "sections"]
