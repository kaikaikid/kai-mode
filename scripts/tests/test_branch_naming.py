# -*- coding: utf-8 -*-
"""分支命名口径的守卫：前缀正本在引擎，看板与文档只能镜像，不许各自漂移。

背景（2026-12-02）：`travel/<run_id>` 带斜杠，Git 2.53+ 在 Windows 上写含斜杠 ref 会
静默失败（`update-ref` rc=0 但不落地、`worktree add -b travel/...` 报 rc=128），
所以内核前缀改成 `run-<run_id>`。改的时候前缀散在四处：引擎、看板源、技能说明、
配置模板。漏改任何一处都不报错，只会让看板悄悄少一条证据——所以用测试钉住。
"""

import json
import os
import re
import sys

sys.dont_write_bytecode = True  # 别在技能目录里落 __pycache__（会被装机尺当成正本差异）

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "board", "skills", "board"))

from boarddata.sources import worktrees  # noqa: E402
from engine.coding import worktree  # noqa: E402

SKILL_MD = os.path.join(REPO, "board", "skills", "board", "SKILL.md")
CONFIG_EXAMPLE = os.path.join(
    REPO, "board", "skills", "board", "templates", "board.config.example.json"
)


# ---------------------------------------------------------------- 前缀正本一致性


def test_kernel_prefix_matches_board_mirror():
    """引擎的 BRANCH_PREFIX 与看板镜像必须是同一个值。"""
    assert worktrees.KERNEL_BRANCH_PREFIX == worktree.BRANCH_PREFIX


def test_kernel_prefix_is_first_default():
    """内核现行前缀必须排在默认表第一位（看板按顺序认）。"""
    assert worktrees.DEFAULT_BRANCH_PREFIXES[0] == worktree.BRANCH_PREFIX


def test_engine_legacy_prefixes_are_known_to_board():
    """引擎还认的老前缀，看板也必须认——否则老 run 的收口分支在板上看不见。"""
    for prefix in worktree.LEGACY_BRANCH_PREFIXES:
        assert prefix in worktrees.DEFAULT_BRANCH_PREFIXES, (
            f"引擎仍认 {prefix!r}（老 run 要能 merge 回来），看板默认表却没有它"
        )


def test_branch_name_has_no_slash():
    """根因守卫：现行前缀绝不能含斜杠。

    Git 2.53.0.windows.1 下 `refs/heads/<含斜杠>` 写入静默失败，6 个门禁测试因此挂。
    这条断言就是防止有人再把它改回 `travel/<run_id>` 那种形态。
    """
    name = worktree.branch_name("r-x")
    assert "/" not in name, f"分支名 {name!r} 含斜杠，Windows Git 会静默写不进去"
    assert name == worktree.BRANCH_PREFIX + "r-x"


def test_merge_subject_derived_from_branch_name():
    """合并提交标题必须由 branch_name 推导，不许自己再拼一份前缀。"""
    assert worktree.merge_subject("r-x") == "merge " + worktree.branch_name("r-x")


# ---------------------------------------------------------------- 文档与模板同步


def _skill_prefix_list():
    """SKILL.md 里 git-worktrees 那一行写的默认前缀列表。"""
    text = open(SKILL_MD, encoding="utf-8").read()
    row = next((ln for ln in text.splitlines() if "git-worktrees" in ln), None)
    assert row, "SKILL.md 里找不到 git-worktrees 这一行"
    m = re.search(r"默认\s*`(\[[^`]*\])`", row)
    assert m, f"SKILL.md 的 git-worktrees 行没写默认前缀列表：{row}"
    return json.loads(m.group(1))


def test_skill_md_lockstep():
    """技能说明里的默认前缀必须与看板代码一致。"""
    assert _skill_prefix_list() == list(worktrees.DEFAULT_BRANCH_PREFIXES)


def test_config_example_lockstep():
    """示例配置里的前缀必须与看板代码一致。"""
    data = json.load(open(CONFIG_EXAMPLE, encoding="utf-8"))
    src = next(
        s for s in data["sources"] if s.get("type") == "git-worktrees"
    )
    assert src["branch_prefix"] == worktree.BRANCH_PREFIX
    assert src["branch_prefixes"][0] == worktree.BRANCH_PREFIX
    for prefix in src["branch_prefixes"]:
        assert prefix in worktrees.DEFAULT_BRANCH_PREFIXES


# ---------------------------------------------------------------- 采集行为回归


def _fake_repo(monkeypatch, branches):
    """把 git 读分支的三个函数换成假的，collect 就能离线跑。"""
    monkeypatch.setattr(worktrees, "_worktrees", lambda root: list(branches))
    monkeypatch.setattr(worktrees, "_local_branches", lambda root: [])
    monkeypatch.setattr(worktrees, "_branch_dates", lambda root: {b: "2026-12-02T00:00:00" for b in branches})
    return {"repo_root": "unused"}


def test_ticket_branch_still_makes_issue(monkeypatch):
    """带票号的老形态分支照旧出票据条目。"""
    ctx = _fake_repo(monkeypatch, ["travel/123-fix-login"])
    out = worktrees.collect({}, ctx)
    assert out["status"] == "ok"
    assert len(out["flights"]) == 1
    assert out["flights"][0]["uid"] == "issue:123"
    assert out["flights"][0]["ticket"] == "#123"


def test_run_branch_is_not_dropped(monkeypatch):
    """内核现行 run- 分支必须留下证据，不能被静默吞掉。

    2026-12-02 之前：`EXEC` 正则要求 `<前缀>/<票号>`，`run-<run_id>` 没斜杠永远匹配不上，
    `continue` 之后 flights 为空，detail 却照样报「N 个施工中分支」——
    看板施工中证据整段消失，还不报错。
    """
    ctx = _fake_repo(monkeypatch, ["run-r-nc"])
    out = worktrees.collect({}, ctx)
    assert out["status"] == "ok"
    assert len(out["flights"]) == 1, "run 分支被丢了"
    rec = out["flights"][0]
    assert rec["uid"] == "run:r-nc"      # 与 coding-runs 源同形，有 state.json 时自动合并
    assert rec["ticket"] == ""            # 票号身份交给 coding-runs，别在这儿瞎猜
    assert rec["branches"] == ["run-r-nc"]
    assert rec["updated_at"] == "2026-12-02T00:00:00"


def test_run_branch_merges_into_coding_run(monkeypatch):
    """同一个 run 的分支证据与 coding-runs 条目 uid 相同，合并后仍是同一个键。"""
    import boarddata.collect as collector

    ctx = _fake_repo(monkeypatch, ["run-r-nc"])
    wt = worktrees.collect({}, ctx)["flights"][0]
    run = {"uid": "run:r-nc", "ticket": "#77", "title": "修登录", "branches": []}
    merged = collector.merge_flights([wt, run])
    assert list(merged) == ["run:r-nc"]
    assert merged["run:r-nc"]["ticket"] == "#77"          # coding-runs 给了票号就优先用
    assert merged["run:r-nc"]["branches"] == ["run-r-nc"]  # 分支证据不丢


def test_detail_counts_match_cards(monkeypatch):
    """detail 说的条数必须和真正产出的卡片条数一致，不许谎报。"""
    ctx = _fake_repo(monkeypatch, ["run-r-nc", "travel/123-fix"])
    out = worktrees.collect({}, ctx)
    assert len(out["flights"]) == 2
    assert "2 条" in out["detail"]
