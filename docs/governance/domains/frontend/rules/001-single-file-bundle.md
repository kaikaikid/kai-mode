---
id: frontend-single-file-001
kind: rule
title: 前端产物单文件自包含（JS/CSS/运行时内联，不依赖 CDN）
level: L1
domain: frontend
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: 人工检查清单：产物 HTML 无 http(s) 外链 script/link + astryx doctor --built 0 fail
---

# 前端产物单文件自包含

交付给宿主或 artifact 的前端页面必须是单个 HTML 文件：脚本、样式、字体与 React 运行时全部内联。

- 不引用 CDN、不引用远端字体、不把关键资源放在外部 URL。
- 主题字体本地内联；构建后检查 `<script src="http...">` 与 `<link href="http...">` 为零命中。
- 发布走官方 artifact 通道，产物由构建脚本生成，不手改。
