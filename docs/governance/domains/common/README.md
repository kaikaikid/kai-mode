# 通用底线与跨域规则（common）

> 域：common。有 owner 且至少一条可验证方式才能 active；否则最多 trial。跨域规则放 common，域间只引用不复制。

## 管什么

宪法底线、冲突优先级、单一事实源、适用性判断。

## 不管什么

业务语义与具体技术栈规则。

## 相邻域

design-ui, security, documentation

## 规则

见 `rules/`。每条规则带 frontmatter（id/kind/title/level/domain/class/status/version/owner/scope/verification），ID 生效后不改，退役号永不复用。

## 例子

见 `examples/`。例子只示范形状，不复制正文。

## 校验

见 `verify/`。能机械判定的转门禁；语义判断留正文并在 Registry 记 verification。
