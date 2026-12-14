---
name: smith
status: active
approved_by: human:kaikaikid
approved: 2026-12-14
sources:
  - resource: "references/gate-errors.md"
    note: "阶段 2 四道闸的错误码与对症修法"
  - resource: "references/embed-viewer.md"
    note: "阶段 3 交付物接进页面的两条路与判定"
description: >
  代码分析→结构化数据→门禁校验→可交互交付物，四阶段一条链。把"仓里到底有什么"
  变成一张能点、能缩放、能导出、且过得了自动闸的交付物；不是画图。
  触发：出架构图／结构快照／架构诊断／"把这张图画出来"／"结构页又崩了"／
  要给仓或模块产一份可交互的依赖视图。
version: 0.1.0
updated: 2026-12-14
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 铸件流水线
---

# smith —— 取数、定型、过闸、交货

## 角色定位

四阶段流水线，每阶段有独立正物与可判终点，**阶段之间只认产物不认口头**：

```text
代码分析 → 结构化数据 → 门禁校验 → 可交互交付物
(仓内事实)   (candidate)    (四道闸)     (原生 Viewer)
```

**不是什么**：不是"用 AI 画一张 Mermaid"。Mermaid 是文本语法，出图即终态，没有校验、
没有可交互、改一次崩一次。smith 的价值 90% 在中间两段——把事实压成 schema 化数据，
再用四道自动闸把"看着像成了"挡回去。

**旧路径**：`scripts/publish_structure.py` 保留可用但不再是新增页面入口。它
`extract_svg` 把 Viewer 拆成裸矢量图，再靠五处正则补丁（补 `data-theme`、重挂
`:root` 变量、删 style、改图例文案、平移 y、改 viewBox）硬塞进页面——Viewer 一升级
就崩，这就是"结构快照页是崩的"的技术根因。新增页面一律走本流水线，内嵌原生 Viewer。

## 怎么走

一条命令跑完四段，也可以按段停：

```bash
python scripts/archify_flow.py --out workbench/dist/structure.html
```

1. **取数** —— `archify_build.py` 从仓里读事实（scenes／role-instructions／plugins／
   doctor／keep-fit／dirty），产 `structure.architecture.json`。
   **终点**：`components ≥ 1`，否则 exit 3，空图不许进闸。
2. **门禁** —— 进 WSL ext4 跑 `validate` → `finalize`，四道闸
   `validate / deliver / check / browser-check` 必须全 `pass`。
   **终点**：exit 0 且收据四项全绿。任一红 → exit 4，看
   [`references/gate-errors.md`](references/gate-errors.md) 对症改候选。
3. **交付** —— 回取原生 Viewer HTML，校 `sha256` 与收据 `artifact.sha256` 一致，
   落 `<stem>.receipt.json` 精简收据。
   **终点**：指纹一致 → exit 0；不一致 → exit 5，当失败处理，不许人工放过。

要接进页面（workbench／中控台／独立 artifact），先看
[`references/embed-viewer.md`](references/embed-viewer.md)：锁导航、不跳页、不开新窗的
约束都在那里。

## 硬规则

- **NTFS 上禁止跑 `validate` / `finalize`**。实测必报 `output/target-changed`
  （`candidate-identity-changed`）：archify 原子发布要比对候选与目标的 stat 身份，
  Windows 拿不到稳定 inode。第 3、4 段一律 `wsl -u root -e`，候选与产物也生成在 ext4
  （`/root/work/<run-id>`）再回取。别试绕过，这条是平台事实不是权限问题。
- **一次一条命令，不切片**。取数已经并进门禁链，别拆成"先取数看一眼、再单独 finalize"。
- **每次独立 run 目录**。收据是 sidecar，同目录重复跑会报
  `finalize-receipt-changed-during-inspection`；`--run-id` 默认按时间戳自动分开。
- **改几何只改 `archify_build.py`**，不改 Viewer、不改渲染后的 HTML。Viewer 是上游
  产物，手改等于给自己埋下一次崩。
- **布局告警只修一轮**。`visualReviewRecommendation` 是建议不是闸；四闸绿即可交付，
  按 hint 修一次再看，仍不满意的记为已知项，不起第二轮摆位。
- **收据是唯一证据**。"生成成功""看着没问题"都不算，只认 `finalize.json` 的
  `status=pass` + 四闸 + sha256 三件对齐。

## 验证

```bash
python scripts/archify_flow.py --out temp/archify-out/structure.html   # 应 exit 0
```

## 正本

- `scripts/archify_flow.py` —— 四阶段链路器，退出码 0/2/3/4/5/6 全有序
- `scripts/archify_build.py` —— 取数与几何（四层 + 记录层贯穿）
- `scripts/doctorlib/checks_page.py` —— 页面侧门禁：图例 ≥4、节点 ≥12、必须有 `data-theme="dark"`
- `references/gate-errors.md` —— 门禁错误码与对症修法
- `references/embed-viewer.md` —— 把 Viewer 接进页面的约束与做法
