---
id: common-single-source-001
kind: rule
title: 一语义一个家（同一规则只留一处正本，其余只写指针）
level: L0
domain: common
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor canon-dup + doctor summary-derived
---

# 一语义一个家

同一语义在仓内只允许一个正本文件、一个段落。其它位置只写指针，不复制正文。

- 判据只认正本；发现两处同义正文，先合并回正本再留指针。
- 派生体例（总结措辞、状态词、字段名）跟唯一家走，由 `canon-dup` 与 `summary-derived` 门禁盯住。
- 新开一份文档前先搜同义正本；搜到就改指针，不新建第二份。
