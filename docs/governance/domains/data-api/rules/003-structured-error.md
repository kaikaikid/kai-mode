---
id: data-api-error-003
kind: rule
title: 外部调用失败返回结构化错误（禁止静默零值兜底）
level: L1
domain: data-api
type: default
class: default
status: trial
version: 0.1.0
owner: kai-mode
scope: global
verification: 待补：失败分支评审清单（错误码／错误消息／退出码）
---

# 外部调用失败返回结构化错误

外部服务或文件读取失败时，返回带错误码与错误消息的结构化结果，不用零值或空列表静默兜底。

- 调用方必须能区分「真的为空」与「读取失败」。
- 命令行脚本失败时给出非零退出码与可读原因。
- 本规则暂为 `trial`，待补失败分支自动化用例后再评估晋升。
