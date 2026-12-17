# 贡献本仓

> 本文件只给流程指针，步骤正本在 `skills/gold/SKILL.md`。

## 开票六件套

开票缺一件不开工：目标一句话、AC 逐条可机检、允许修改、禁止修改、验证命令、依赖与红线。GitHub 命令必须显式带 `--repo kaikaikid/kai-mode`。

## 提交前验证

```bash
python scripts/doctor.py --json
python scripts/check-registry.py
python scripts/plugin-check.py
python scripts/gen-adr-index.py --check
```

## 红线

- 不删门禁、不放宽判据换绿。
- 不删未提交内容；生成物只走生成器，禁手改。
- 不提交运行数据与缓存；`boards/` 下被锁文件先走权限修复再谈回填。
- 推送、撤中央库件、改权限须先获授权并留读数。
