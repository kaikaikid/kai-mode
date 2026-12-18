# Issue tracker：{{PLATFORM}}

> 本文件由 kai-mode 初始化器生成，是 `.ai/kai-mode.project.json` `issue` 段的派生视图。
> 票源、仓名要改：先改实例再重跑初始化（已有文件不覆盖，需先删再跑）。不要把这里当第二份事实源。

- 项目：{{PROJECT}}
- 平台：{{PLATFORM}}
- 票仓：{{REPO}}

## 口径

- `github`：票开在 {{REPO}}。`gh` 命令一律显式带 `--repo {{REPO}}`，不靠当前目录推断；开票归属守卫会拦不带 `--repo` 的 `gh issue create`。
- `none`：本项目不接远端票源，票面与状态走本地交接面 `{{HANDOFF_DIR}}/60-board/`，不起 GitHub Issue。
- 框架／kai-mode 自身的缺陷报 kai-mode 仓，不混进本项目票面。
- PR 默认不是请求面：issue 是唯一请求入口；要收 PR 作请求面，由用户在项目 AGENTS.md 拍板，不默认开启。
- 分诊标签见同目录 `triage-labels.md`；领域词与 ADR 见 `domain.md`。

## 命令（仅 github 平台）

```bash
gh issue create --repo {{REPO}} --title "..." --body "..."
gh issue list   --repo {{REPO}} --state open
gh issue view   <n> --repo {{REPO}} --comments
gh issue comment <n> --repo {{REPO}} --body "..."
gh issue edit   <n> --repo {{REPO}} --add-label ready-for-agent
gh issue close  <n> --repo {{REPO}} --comment "..."
```

## 读票约定

票面正文承载 AC、允许修改、验证命令；最新状态看最后一条以 `verdict=` 开头的评论。
