# check 子命令：只读漂移对账

适用：已 fork 成自有件的 skill，人工检查上游有没有新动作。

## 步骤

1. 读 `skills/<name>/references/source.md` 的基线 commit/hash 与差异表；缺则红。
2. 用 `gh` 查上游当前状态：`gh api repos/<owner>/<repo>/commits?path=<path>&per_page=1`；读不到退回本机上游副本；都取不到如实写「未取到＋原因」，不猜。
3. 出差异报告：上游新增／改动／删除，分别对照本仓 fork 件对应段，标「本仓动过／没动过」。
4. 给四选一选项卡：并入上游改动／只记不并／本仓版覆盖上游记录／暂缓。推荐项排首位并留自由输入口，判据指 `../principles/SKILL.md` §拷问一次一问。
5. 仅用户选了「并入」或「本仓版覆盖」才动手：改 fork 件、升 version、更新 source.md 基线、跑门禁。选「只记不并」写 source.md 待办行；选「暂缓」只留本次报告，不改文件。

## 硬规则

- check 绝不自动合并；脚本只写 stdout 报告，退出码 0 表示报告生成，不代表无差异。
- 上游仍有同名中央库条目且用户明确不撤时才允许不加前缀；否则 fork 一律不加前缀。
- 不删判据换绿，不 commit/push。

## 正例

`check_upstream_drift.py --repo . --skill grilling --report-only`：读 source.md 基线，输出「上游当前 commit 与基线是否相同」「差异条目数」「建议选项卡」，工作树字节不变。

## 反例

脚本自动写回 SKILL.md：违反只读，判红。
source.md 没有基线 hash 仍输出「无差异」：判红，必须写「基线缺失，无法对账」。
