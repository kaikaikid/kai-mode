# 视觉令牌与页面规格（design-ui）

> 域：design-ui。有 owner 且至少一条可验证方式才能 active；否则最多 trial。跨域规则放 common，域间只引用不复制。

## 管什么

令牌唯一源、页面规格 page-spec、原型白名单、可访问性。

## 不管什么

品牌色与项目组件库。

## 相邻域

frontend, documentation

## 规则

见 `rules/`。每条规则带 frontmatter（id/kind/title/level/domain/class/status/version/owner/scope/verification），ID 生效后不改，退役号永不复用。

## 例子

见 `examples/`。例子只示范形状，不复制正文。

## 校验

见 `verify/`。能机械判定的转门禁；语义判断留正文并在 Registry 记 verification。
