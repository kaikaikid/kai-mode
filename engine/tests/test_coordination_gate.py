"""fleet claim 协调账本门（#169 / ADR-0076 D3）：带 coordination_id 三拒、
未带重叠拒、无重叠放行、账本不存在跳过、plan 规范化贯通。

每例都显式把 KAI_COORD_LEDGER 指到 tmp 账本（或不存在路径），不碰真实账本、
不依赖本机 Shared 目录在不在——「无账本环境不回归」由不存在路径那例守着。
校验和在此按 scripts/coordination.py 原算法独立重算（不 import 门模块的
checksum，避免实现与测试同错），与 fixture 生成口径一致。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CODING = REPO / "engine" / "coding_main.py"
PY = sys.executable


def _checksum(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _ac_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def entry(eid="CTR-0001", *, status="frozen", touchset=("engine/coding/cli.py",),
          tamper=False) -> dict:
    e = {
        "id": eid, "title": f"ledger entry {eid}", "region_id": "kai-mode",
        "touchset": list(touchset), "owner": "kai-team", "ticket": "#169",
        "status": status,
        "ac_hash": _ac_hash("fixture AC") if status in ("frozen", "claimed", "closing") else "",
        "created_at": "2026-12-19T10:00:00", "updated_at": "2026-12-19T10:00:00",
    }
    if status == "claimed":
        e["claimed_by"] = "exec-lead"
    e["checksum"] = _checksum(e)
    if tamper:  # 改了正文不重算校验和 = 手改账本的形状
        e["title"] = "tampered title"
    return e


def write_ledger(path: Path, entries: list[dict]) -> Path:
    path.write_text(json.dumps({"schema": "coordination-ledger/1", "entries": entries},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def cli(root: Path, ledger: Path, *args: str, expect: int = 0) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["KAI_COORD_LEDGER"] = str(ledger)
    r = subprocess.run([PY, str(CODING), *args], cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    assert r.returncode == expect, (
        f"{args} -> rc={r.returncode} (expected {expect})\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r


def task(tid="t1", *, touchset=("a.py",), coordination_id=None, status="pending") -> dict:
    t = {"id": tid, "title": tid, "brief": f"do {tid}", "tier": "light", "deps": [],
         "touchset": list(touchset), "ac": [f"{tid} ok"], "ui": False,
         "status": status, "attempts": 0, "session_id": None}
    if coordination_id is not None:
        t["coordination_id"] = coordination_id
    return t


def write_state(root: Path, *, tasks: list[dict], phase="delegating", run_id="r-ctr") -> Path:
    # .git 空标记：repo_root 靠祖先链 .git 定位仓根，worktree 内 basetemp 的祖先链
    # 会先撞上主仓 .git 而不是假仓——钉死假仓自己是仓，两种布局下都成立。
    (root / ".git").mkdir(parents=True, exist_ok=True)
    d = root / ".coding" / "runs" / run_id
    d.mkdir(parents=True, exist_ok=True)
    state = {"run_id": run_id, "phase": phase, "issue": "#169", "priority": "normal",
             "fleet_id": "host-1", "ship_limit": 2, "crew_limit": 5,
             "base_branch": "main", "branch": f"run-{run_id}", "worktree": str(root),
             "gates": {"g0": "approved", "g1": "skipped", "g2": "pending"},
             "tasks": tasks, "sessions": [],
             "resume": {"last_accepted": None, "next_action": "plan"}}
    p = d / "state.json"
    p.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    return p


def read_state(root: Path, run_id="r-ctr") -> dict:
    return json.loads((root / ".coding" / "runs" / run_id / "state.json").read_text(encoding="utf-8"))


def claim_ok(root, ledger, tid="t1"):
    return json.loads(cli(root, ledger, "claim", "r-ctr", tid).stdout)


# ---------------------------------------------------------------------------
# 无账本跳过（V6）+ 无重叠放行

def test_missing_ledger_skips_gate(tmp_path):
    """账本文件不存在：带不带 coordination_id 都不拦（未装账本的仓既有流程不变）。"""
    root = tmp_path / "repo"
    root.mkdir()
    missing = tmp_path / "no-such-ledger.json"
    write_state(root, tasks=[task(coordination_id="CTR-0001")])
    card = claim_ok(root, missing)
    assert card["task_id"] == "t1"
    assert read_state(root)["tasks"][0]["status"] == "running"


def test_no_overlap_passes_with_ledger(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry()])
    write_state(root, tasks=[task(touchset=("docs/guide.md",))])
    assert claim_ok(root, ledger)["task_id"] == "t1"


def test_generated_prefix_overlap_is_exempt(tmp_path):
    """生成物豁免：只碰 docs/adr/README.md 这类豁免面不拦。"""
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json",
                          [entry(touchset=("docs/adr/README.md", "manual/output.md"))])
    write_state(root, tasks=[task(touchset=("docs/adr/README.md", "manual/output.md"))])
    assert claim_ok(root, ledger)["task_id"] == "t1"


# ---------------------------------------------------------------------------
# 未带 coordination_id：重叠拒

def test_overlap_without_coordination_id_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry()])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py",))])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr
    assert "先登记冻结" in r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


def test_overlap_with_claimed_and_closing_entries_rejected(tmp_path):
    for status in ("claimed", "closing"):
        root = tmp_path / status
        root.mkdir()
        ledger = write_ledger(tmp_path / f"ledger-{status}.json", [entry(status=status)])
        write_state(root, tasks=[task(touchset=("engine/coding/",))])
        r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "CTR-0001" in r.stderr, r.stderr
        assert read_state(root)["tasks"][0]["status"] == "pending"


def test_overlap_only_in_registered_entry_passes(tmp_path):
    """未带 id 时只拦 frozen/claimed/closing；registered 条目不拦派工（口径按任务卡）。"""
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(status="registered")])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py",))])
    assert claim_ok(root, ledger)["task_id"] == "t1"


# ---------------------------------------------------------------------------
# 带 coordination_id：放行 + 三拒（不存在 / 状态不对 / 校验和坏）

def test_with_coordination_id_frozen_passes(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry()])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py",), coordination_id="CTR-0001")])
    assert claim_ok(root, ledger)["task_id"] == "t1"


def test_with_coordination_id_not_found_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry()])
    write_state(root, tasks=[task(coordination_id="CTR-9999")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-9999" in r.stderr and "不存在" in r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


def test_with_coordination_id_wrong_status_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(status="registered")])
    write_state(root, tasks=[task(coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "registered" in r.stderr and "frozen/claimed" in r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


def test_with_coordination_id_bad_checksum_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(tamper=True)])
    write_state(root, tasks=[task(coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "校验和不符" in r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


# ---------------------------------------------------------------------------
# plan 规范化贯通 coordination_id

def test_plan_preserves_coordination_id_and_defaults_empty(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    write_state(root, tasks=[], phase="planning")
    plan_file = tmp_path / "tasks.json"
    plan_file.write_text(json.dumps({"tasks": [
        {"id": "t1", "title": "带账本条目", "brief": "b1", "touchset": ["a.py"],
         "coordination_id": "CTR-0001"},
        {"id": "t2", "title": "不带", "brief": "b2", "touchset": ["b.py"]},
    ]}, ensure_ascii=False), encoding="utf-8")
    cli(root, tmp_path / "missing.json", "plan", "r-ctr", "--file", str(plan_file))
    tasks = {t["id"]: t for t in read_state(root)["tasks"]}
    assert tasks["t1"]["coordination_id"] == "CTR-0001"
    assert tasks["t2"]["coordination_id"] == ""  # 缺省空＝旧任务行为不变


# ---------------------------------------------------------------------------
# 审查返工（MAJOR 1）：单段 glob / ? / [ab] / 目录 glob 必须与 scheduler 同口径判中

def test_single_segment_glob_overlap_rejected(tmp_path):
    """账本 frozen ['scripts/doctor.py'] + 任务 ['scripts/*.py'] → 拒（审查复现原例）。"""
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/doctor.py",))])
    write_state(root, tasks=[task(touchset=("scripts/*.py",))])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


def test_question_and_bracket_glob_overlap_rejected(tmp_path):
    """`scripts/?.py`、`scripts/[ab].py`、`a/b/c/*.py` 对具体文件都要判中。"""
    for i, (ledger_ts, task_ts) in enumerate([
        (("scripts/doctor.py",), ("scripts/?.py",)),
        (("scripts/a.py",), ("scripts/[ab].py",)),
        (("a/b/c/d.py",), ("a/b/c/*.py",)),
    ]):
        root = tmp_path / f"repo{i}"
        root.mkdir()
        ledger = write_ledger(tmp_path / f"ledger{i}.json", [entry(touchset=ledger_ts)])
        write_state(root, tasks=[task(touchset=task_ts)])
        r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, (task_ts, r.stderr)
        assert read_state(root)["tasks"][0]["status"] == "pending"


def test_directory_glob_overlap_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/doctorlib/x.py",))])
    write_state(root, tasks=[task(touchset=("scripts/doctorlib/**",))])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, r.stderr


def test_gate_overlaps_matches_scheduler_for_glob_forms():
    """门模块 overlaps 与 scheduler.touchsets_overlap 同口径（不再另造匹配）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate
    from coding import scheduler

    pairs = [
        (["scripts/*.py"], ["scripts/doctor.py"]),
        (["scripts/?.py"], ["scripts/doctor.py"]),
        (["scripts/[ab].py"], ["scripts/a.py"]),
        (["scripts/doctorlib/**"], ["scripts/doctorlib/x.py"]),
        (["scripts/doctor.py"], ["scripts/*.py"]),
    ]
    for task_ts, ledger_ts in pairs:
        assert scheduler.touchsets_overlap(task_ts, ledger_ts) is True
        assert gate.overlaps(task_ts, ledger_ts), (task_ts, ledger_ts)
        assert gate.overlaps(ledger_ts, task_ts), (ledger_ts, task_ts)


# ---------------------------------------------------------------------------
# 审查返工（MAJOR 2）：生成物豁免与正本逐字同口径（只用 startswith，不做 rstrip 等值）

def test_bare_directory_name_is_not_exempt(tmp_path):
    """正本 cmd_register 的 strip('/') 产出裸目录名；`manual` vs `manual` 正本判重叠，门也要拦。"""
    for i, name in enumerate(("manual", "boards", "handoff/60-board")):
        root = tmp_path / f"repo{i}"
        root.mkdir()
        ledger = write_ledger(tmp_path / f"ledger{i}.json", [entry(touchset=(name,))])
        write_state(root, tasks=[task(touchset=(name,))])
        r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, (name, r.stderr)
        assert read_state(root)["tasks"][0]["status"] == "pending"


def test_generated_prefix_exemption_is_literal_startswith():
    """豁免只看原始串 startswith：`manual/...` 豁免、裸 `manual` 不豁免（与正本同口径）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate.overlaps(["manual/x.md"], ["manual/x.md"]) == []
    assert gate.overlaps(["docs/adr/README.md"], ["docs/adr/README.md"]) == []
    assert gate.overlaps(["manual"], ["manual"])
    # 任一串带豁免前缀即跳过该对（正本逐对 startswith 语义）
    assert gate.overlaps(["manual"], ["manual/x.md"]) == []


# ---------------------------------------------------------------------------
# 审查返工（MINOR）：带 id 也须落在登记面内 + 不与其他进行中条目重叠

def test_with_coordination_id_touchset_outside_registered_rejected(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json",
                          [entry(touchset=("engine/coding/cli.py",))])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py", "scripts/other.py"),
                                  coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "不在条目" in r.stderr and "先改登记" in r.stderr, r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"


def test_with_coordination_id_glob_wider_than_registered_rejected(tmp_path):
    """登记单文件、任务整目录 glob＝宽于登记面，拒；登记目录、任务其下 glob 放行。"""
    root = tmp_path / "repo1"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger1.json",
                          [entry(touchset=("engine/coding/cli.py",))])
    write_state(root, tasks=[task(touchset=("engine/coding/*.py",), coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr

    root2 = tmp_path / "repo2"
    root2.mkdir()
    ledger2 = write_ledger(tmp_path / "ledger2.json",
                           [entry(touchset=("engine/coding/",))])
    write_state(root2, tasks=[task(touchset=("engine/coding/*.py",), coordination_id="CTR-0001")])
    assert claim_ok(root2, ledger2)["task_id"] == "t1"


def test_with_coordination_id_overlaps_other_active_entry_rejected(tmp_path):
    """带 id 仍须过「与其他进行中条目重叠」检查（自己那条除外）。"""
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [
        entry("CTR-0001", status="frozen", touchset=("engine/coding/", "scripts/")),
        entry("CTR-0002", status="claimed", touchset=("scripts/doctor.py",)),
    ])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py", "scripts/*.py"),
                                  coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0002" in r.stderr and "其他进行中条目" in r.stderr, r.stderr
    assert "CTR-0001（" not in r.stderr  # 自己那条不算冲突
    assert read_state(root)["tasks"][0]["status"] == "pending"

    # 不碰 CTR-0002 的登记面 → 放行
    root2 = tmp_path / "repo2"
    root2.mkdir()
    write_state(root2, tasks=[task(touchset=("engine/coding/cli.py",), coordination_id="CTR-0001")])
    assert claim_ok(root2, ledger)["task_id"] == "t1"


# ---------------------------------------------------------------------------
# 审查返工（MINOR）：幂等重放也过账本门

def test_idempotent_replay_still_checks_ledger(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json",
                          [entry(touchset=("engine/coding/cli.py",))])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py",), coordination_id="CTR-0001")])
    first = claim_ok(root, ledger)
    assert claim_ok(root, ledger) == first  # 条目仍 frozen 且校验和未变 → 重放照常

    # 正常流转 frozen→claimed（校验和随重算更新）→ 重放仍 rc=0、同卡
    write_ledger(ledger, [entry(status="claimed", touchset=("engine/coding/cli.py",))])
    assert claim_ok(root, ledger) == first

    # 账本条目被 release（合法校验和）→ 重放拒
    write_ledger(ledger, [entry(status="released", touchset=("engine/coding/cli.py",))])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "released" in r.stderr, r.stderr
    assert read_state(root)["tasks"][0]["status"] == "running"


def test_idempotent_replay_rejected_on_tampered_checksum(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json",
                          [entry(touchset=("engine/coding/cli.py",))])
    write_state(root, tasks=[task(touchset=("engine/coding/cli.py",), coordination_id="CTR-0001")])
    claim_ok(root, ledger)
    write_ledger(ledger, [entry(touchset=("engine/coding/cli.py",), tamper=True)])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "校验和不符" in r.stderr, r.stderr


# ---------------------------------------------------------------------------
# 复审返工（MAJOR）：根级 glob 兜底（gate 侧 fail-closed）+ 登记面真包含判定

def test_root_level_glob_overlap_rejected(tmp_path):
    """`**`/`*`/`**/*.py` 对具体文件与目录前缀账本条目都必须被拒（不得绕过账本门）。"""
    for i, (glob, ledger_ts) in enumerate([
        ("**", ("scripts/doctor.py",)),
        ("*", ("scripts/doctor.py",)),
        ("**/*.py", ("scripts/doctor.py",)),
        ("**", ("scripts/doctorlib/",)),
        ("*", ("scripts/doctorlib",)),
        ("**/*.py", ("scripts/doctorlib/",)),
    ]):
        root = tmp_path / f"repo{i}"
        root.mkdir()
        ledger = write_ledger(tmp_path / f"ledger{i}.json", [entry(touchset=ledger_ts)])
        write_state(root, tasks=[task(touchset=(glob,))])
        r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, (glob, ledger_ts, r.stderr)
        assert read_state(root)["tasks"][0]["status"] == "pending"


def test_root_glob_gate_overlaps_unit():
    """gate.overlaps 对根级 glob 双向保守判中；scheduler 自身语义未改。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate
    from coding import scheduler

    for g in ("**", "*", "**/*.py"):
        assert scheduler._static_prefix(g) == ""
        assert scheduler.touchsets_overlap([g], ["scripts/doctor.py"]) is False  # 内核既有语义不动
        assert gate.overlaps([g], ["scripts/doctor.py"]), g
        assert gate.overlaps(["scripts/doctor.py"], [g]), g
        assert gate.overlaps([g], ["scripts/doctorlib"]), g
    # 非根 glob 仍走 scheduler 同口径
    assert gate.overlaps(["scripts/**"], ["scripts/doctor.py"])
    assert gate.overlaps(["scripts/*.py"], ["scripts/doctor.py"])


def test_non_overlapping_task_still_passes_with_root_glob_fallback(tmp_path):
    """反例：任务面 docs/guide.md 对账本 scripts/doctor.py 仍放行（兜底不是误拦一切）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate.overlaps(["docs/guide.md"], ["scripts/doctor.py"]) == []
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/doctor.py",))])
    write_state(root, tasks=[task(touchset=("docs/guide.md",))])
    assert claim_ok(root, ledger)["task_id"] == "t1"


def test_with_coordination_id_entry_glob_covers_task_path(tmp_path):
    """带 id：登记 glob 用路径段级 fnmatch 判覆盖——包住任务路径放行、包不住/更宽都拒。"""
    # 登记 scripts/*.py，任务 scripts/doctor.py → 覆盖，放行
    root = tmp_path / "repo1"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger1.json",
                          [entry(touchset=("scripts/*.py",))])
    write_state(root, tasks=[task(touchset=("scripts/doctor.py",), coordination_id="CTR-0001")])
    assert claim_ok(root, ledger)["task_id"] == "t1"

    # 登记 scripts/*.py，任务 scripts/doctorlib/x.py → `*` 不跨 `/`，不覆盖，拒
    root2 = tmp_path / "repo2"
    root2.mkdir()
    write_state(root2, tasks=[task(touchset=("scripts/doctorlib/x.py",), coordination_id="CTR-0001")])
    r = cli(root2, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr and "先改登记" in r.stderr, r.stderr

    # 登记 scripts/**（跨段），任务 scripts/doctorlib/x.py → 覆盖，放行
    root3 = tmp_path / "repo3"
    root3.mkdir()
    ledger3 = write_ledger(tmp_path / "ledger3.json",
                           [entry(touchset=("scripts/**",))])
    write_state(root3, tasks=[task(touchset=("scripts/doctorlib/x.py",), coordination_id="CTR-0001")])
    assert claim_ok(root3, ledger3)["task_id"] == "t1"

    # 登记 scripts/*.py，任务面更宽（scripts/** 或 scripts/*.py 同形外）→ 拒
    root4 = tmp_path / "repo4"
    root4.mkdir()
    write_state(root4, tasks=[task(touchset=("scripts/**",), coordination_id="CTR-0001")])
    r = cli(root4, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr

    # 登记 scripts/**，任务根级 glob ** → 比登记宽，拒
    root5 = tmp_path / "repo5"
    root5.mkdir()
    write_state(root5, tasks=[task(touchset=("**",), coordination_id="CTR-0001")])
    r = cli(root5, ledger3, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr

    # 同形 glob（登记 scripts/*.py，任务 scripts/*.py）→ 覆盖，放行
    root6 = tmp_path / "repo6"
    root6.mkdir()
    write_state(root6, tasks=[task(touchset=("scripts/*.py",), coordination_id="CTR-0001")])
    assert claim_ok(root6, ledger)["task_id"] == "t1"


def test_with_coordination_id_root_glob_against_concrete_entry_rejected(tmp_path):
    """登记具体路径时，根级 glob 任务面一律不算在面内（保守拒）。"""
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("engine/coding/cli.py",))])
    write_state(root, tasks=[task(touchset=("**/*.py",), coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr


# ---------------------------------------------------------------------------
# 第三轮复审：缺陷 A（裸目录子树逃逸）+ 缺陷 B（点段逐字口径）

def test_covered_by_directory_subtree_three_forms(tmp_path):
    """缺陷 A 三形态：登记 scripts/* + 任务裸目录 scripts/doctorlib 拒；
    登记 scripts/doctorlib/** + 任务 scripts/doctorlib 放行；
    登记 scripts/doctorlib + 任务 scripts/doctorlib/a 放行。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate._covered_by("scripts/doctorlib", "scripts/*") is False
    assert gate._covered_by("scripts/doctorlib/a", "scripts/doctorlib/*") is False
    assert gate._covered_by("engine", "*") is False
    assert gate._covered_by("scripts/doctorlib", "scripts/doctorlib/**") is True
    assert gate._covered_by("scripts/doctorlib/a", "scripts/doctorlib") is True

    # ① 登记 scripts/*，任务裸目录 scripts/doctorlib：带 id 拒（不带 id 本来就拒）
    root1 = tmp_path / "repo1"
    root1.mkdir()
    ledger1 = write_ledger(tmp_path / "ledger1.json", [entry(touchset=("scripts/*",))])
    write_state(root1, tasks=[task(touchset=("scripts/doctorlib",), coordination_id="CTR-0001")])
    r = cli(root1, ledger1, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr and "先改登记" in r.stderr, r.stderr
    assert read_state(root1)["tasks"][0]["status"] == "pending"

    root1b = tmp_path / "repo1b"
    root1b.mkdir()
    write_state(root1b, tasks=[task(touchset=("scripts/doctorlib",))])
    r = cli(root1b, ledger1, "claim", "r-ctr", "t1", expect=1)
    assert "先登记冻结" in r.stderr, r.stderr  # 不带 id 同样拒，方向一致

    # ② 登记 scripts/doctorlib/**，任务裸目录 scripts/doctorlib：** 包住整棵子树 → 放行
    root2 = tmp_path / "repo2"
    root2.mkdir()
    ledger2 = write_ledger(tmp_path / "ledger2.json",
                           [entry(touchset=("scripts/doctorlib/**",))])
    write_state(root2, tasks=[task(touchset=("scripts/doctorlib",), coordination_id="CTR-0001")])
    assert claim_ok(root2, ledger2)["task_id"] == "t1"

    # ③ 登记具体目录 scripts/doctorlib，任务其下 scripts/doctorlib/a → 放行
    root3 = tmp_path / "repo3"
    root3.mkdir()
    ledger3 = write_ledger(tmp_path / "ledger3.json",
                           [entry(touchset=("scripts/doctorlib",))])
    write_state(root3, tasks=[task(touchset=("scripts/doctorlib/a",), coordination_id="CTR-0001")])
    assert claim_ok(root3, ledger3)["task_id"] == "t1"


def test_covered_by_narrower_glob_than_registration_still_rejected(tmp_path):
    """INFO C 边界：两边都是通配只认同形；登记 scripts/** 配任务 scripts/*.py 仍保守拒。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate._covered_by("scripts/*.py", "scripts/**") is False
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/**",))])
    write_state(root, tasks=[task(touchset=("scripts/*.py",), coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr


def test_dot_segment_forms_not_normalized_rejected(tmp_path):
    """缺陷 B：正本 overlaps 不归一化点段、会拦的形态，门侧同样拦（不剥前导 ./）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    # 正本逐字口径会命中的点段形态（原始串 startswith）：门侧必须命中
    assert gate.overlaps(["./scripts/x.py"], ["."]), "正本 ./scripts/x.py × . 命中"
    assert gate.overlaps(["docs/./guide.md"], ["docs"]), "正本 docs/./guide.md × docs 命中"
    assert gate.overlaps(["."], ["."])
    assert gate.overlaps(["./scripts/x.py"], ["./scripts"])
    # 正本不命中、门侧也不得凭空相等（不剥 ./ 替它归一化）
    assert gate.overlaps(["./scripts/x.py"], ["scripts/doctor.py"]) == []
    assert gate.overlaps(["./scripts/x.py"], ["scripts/x.py"]) == []

    # 端到端：账本 docs + 任务 docs/./guide.md → 拒；账本 . + 任务 ./scripts/x.py → 拒
    root1 = tmp_path / "repo1"
    root1.mkdir()
    ledger1 = write_ledger(tmp_path / "ledger1.json", [entry(touchset=("docs",))])
    write_state(root1, tasks=[task(touchset=("docs/./guide.md",))])
    r = cli(root1, ledger1, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr and "先登记冻结" in r.stderr, r.stderr
    assert read_state(root1)["tasks"][0]["status"] == "pending"

    root2 = tmp_path / "repo2"
    root2.mkdir()
    ledger2 = write_ledger(tmp_path / "ledger2.json", [entry(touchset=(".",))])
    write_state(root2, tasks=[task(touchset=("./scripts/x.py",))])
    r = cli(root2, ledger2, "claim", "r-ctr", "t1", expect=1)
    assert "CTR-0001" in r.stderr, r.stderr
    assert read_state(root2)["tasks"][0]["status"] == "pending"

    # 带 id 时点段也不替它归一化：登记 scripts/x.py，任务 ./scripts/x.py 不在登记面内
    root3 = tmp_path / "repo3"
    root3.mkdir()
    ledger3 = write_ledger(tmp_path / "ledger3.json", [entry(touchset=("scripts/x.py",))])
    write_state(root3, tasks=[task(touchset=("./scripts/x.py",), coordination_id="CTR-0001")])
    r = cli(root3, ledger3, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr, r.stderr


# ---------------------------------------------------------------------------
# 第四轮复审：缺陷 A2（带点目录名仍逃逸）——不猜文件/目录，保守按子树判

def test_dotted_directory_names_cannot_escape_with_coordination_id(tmp_path):
    """三组带点目录名：带 id 与不带 id 都必须 rc=1（方向一致），不靠后缀猜目录。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert not hasattr(gate, "_looks_like_dir"), "后缀启发应已删除"

    for i, (reg, task_ts) in enumerate([
        ("scripts/*", "scripts/doctorlib.v2"),
        ("docs/*", "docs/v1.0"),
        ("*/*", "a.b/c"),
    ]):
        assert gate._covered_by(task_ts, reg) is False, (reg, task_ts)
        assert gate.overlaps([task_ts], [reg]), (reg, task_ts)  # 不带 id 的口径仍判重叠

        # 带 id → 拒（不在登记面内）
        root = tmp_path / f"repo{i}"
        root.mkdir()
        ledger = write_ledger(tmp_path / f"ledger{i}.json", [entry(touchset=(reg,))])
        write_state(root, tasks=[task(touchset=(task_ts,), coordination_id="CTR-0001")])
        r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "不在条目" in r.stderr and "先改登记" in r.stderr, (reg, task_ts, r.stderr)
        assert read_state(root)["tasks"][0]["status"] == "pending"

        # 不带 id → 同样拒（方向一致）
        rootb = tmp_path / f"repob{i}"
        rootb.mkdir()
        write_state(rootb, tasks=[task(touchset=(task_ts,))])
        r = cli(rootb, ledger, "claim", "r-ctr", "t1", expect=1)
        assert "先登记冻结" in r.stderr, (reg, task_ts, r.stderr)
        assert read_state(rootb)["tasks"][0]["status"] == "pending"

    # 反向：登记 ** 收尾覆盖整棵子树时，带点目录与其下文件都放行
    root_ok1 = tmp_path / "repo_ok1"
    root_ok1.mkdir()
    ledger_ok = write_ledger(tmp_path / "ledger_ok.json",
                             [entry(touchset=("scripts/doctorlib/**",))])
    write_state(root_ok1, tasks=[task(touchset=("scripts/doctorlib.v2",), coordination_id="CTR-0001")])
    r = cli(root_ok1, ledger_ok, "claim", "r-ctr", "t1", expect=1)
    # 登记 scripts/doctorlib/** 不覆盖 scripts/doctorlib.v2（不同路径）→ 仍保守拒
    assert "不在条目" in r.stderr, r.stderr

    root_ok2 = tmp_path / "repo_ok2"
    root_ok2.mkdir()
    ledger_ok2 = write_ledger(tmp_path / "ledger_ok2.json",
                              [entry(touchset=("scripts/doctorlib.v2/**",))])
    write_state(root_ok2, tasks=[task(touchset=("scripts/doctorlib.v2",), coordination_id="CTR-0001")])
    assert claim_ok(root_ok2, ledger_ok2)["task_id"] == "t1"

    root_ok3 = tmp_path / "repo_ok3"
    root_ok3.mkdir()
    write_state(root_ok3, tasks=[task(touchset=("scripts/doctorlib.v2/x.py",), coordination_id="CTR-0001")])
    assert claim_ok(root_ok3, ledger_ok2)["task_id"] == "t1"


def test_covered_by_glob_registration_still_admits_provable_single_files(tmp_path):
    """登记 scripts/*.py 这类带字面尾巴的 glob：任务单文件匹配上仍放行（不是一律拒）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate._covered_by("scripts/doctor.py", "scripts/*.py") is True
    assert gate._covered_by("scripts/doctorlib/x.py", "scripts/doctorlib/*.py") is True
    assert gate._covered_by("scripts/doctorlib/x.py", "scripts/*.py") is False  # * 不跨 /
    assert gate._covered_by("scripts/doctorlib.v2", "scripts/*.py") is False    # 无字面尾巴证明不了单文件
    assert gate._covered_by("scripts/x.txt", "scripts/*.py") is False

    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/*.py",))])
    write_state(root, tasks=[task(touchset=("scripts/doctor.py",), coordination_id="CTR-0001")])
    assert claim_ok(root, ledger)["task_id"] == "t1"


def test_covered_by_empty_string_branch(tmp_path):
    """存活变异之一：空串分支按相等判（空任务项只在登记项也为空时算覆盖），不抛异常。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate._covered_by("", "") is True
    assert gate._covered_by("", "scripts/*") is False
    assert gate._covered_by("scripts/x.py", "") is False
    assert gate._covered_by("  ", "scripts/*") is False


# ---------------------------------------------------------------------------
# 第五轮终审：A3（双星单探针浅一层）+ A4（字面尾巴重开带点目录）+ 变异存活 5 条

def test_double_star_branch_needs_structural_proof(tmp_path):
    """G02：双星分支单独断言——登记 x/** 覆盖 x 与 x/a.py，不覆盖 w；
    prefix 含任何通配段（x/*/**、scripts/*/[!s]*/**、**/x/**）一律不判覆盖。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    # 双星收尾 + 字面前缀：覆盖 x 与其下任意深度
    assert gate._covered_by("x", "x/**") is True
    assert gate._covered_by("x/a.py", "x/**") is True
    assert gate._covered_by("x/a/b/c.py", "x/**") is True
    # 不在登记前缀下：不覆盖
    assert gate._covered_by("w", "x/**") is False
    assert gate._covered_by("y/z", "x/**") is False
    # prefix 含通配段：结构性证明不过 → 保守拒（不采样、不看探针名）
    assert gate._covered_by("x/y", "x/*/**") is False
    assert gate._covered_by("scripts/doctorlib", "scripts/*/[!s]*/**") is False
    assert gate._covered_by("engine/coding", "engine/*/[!c]*/**") is False
    assert gate._covered_by("a/b", "**/b/**") is False
    assert gate._covered_by("a/b", "*/b/**") is False
    assert gate._subtree_covered("x/**", "x") is True
    assert gate._subtree_covered("x/*/**", "x") is False
    assert not hasattr(gate, "_subtree_probes"), "探针采样已整体废弃"

    # 端到端：登记 scripts/*/[!s]*/** + 任务 scripts/doctorlib 带 id → 拒，不带 id → 拒
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json",
                          [entry(touchset=("scripts/*/[!s]*/**",))])
    write_state(root, tasks=[task(touchset=("scripts/doctorlib",), coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr and "先改登记" in r.stderr, r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"

    root2 = tmp_path / "repo2"
    root2.mkdir()
    write_state(root2, tasks=[task(touchset=("scripts/doctorlib",))])
    r = cli(root2, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "先登记冻结" in r.stderr, r.stderr


def test_single_file_branch_requires_extension_tail_both_sides(tmp_path):
    """A4：单文件放行要「整串命中 + reg 末段含通配且尾巴是扩展名形状 + 任务末段也带扩展名」。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    # 两侧都带扩展名形状 → 放行（确定单文件）
    assert gate._covered_by("scripts/a.py", "scripts/*.py") is True
    assert gate._covered_by("scripts/test_a.py", "scripts/test_*.py") is True
    assert gate._covered_by("scripts/a.py", "scripts/[ab]*.py") is True
    assert gate._covered_by("scripts/ab.py", "scripts/??.py") is True
    assert gate._covered_by("scripts/a.PY", "scripts/*.PY") is True
    assert gate._covered_by("scripts/doctorlib/x.py", "scripts/doctorlib/*.py") is True
    # 整串不命中（* 不跨 /）、后缀不符 → 拒
    assert gate._covered_by("scripts/doctorlib/x.py", "scripts/*.py") is False
    assert gate._covered_by("scripts/x.txt", "scripts/*.py") is False
    # 带点目录形态：尾巴不是扩展名形状（*v2、*.0）→ 拒
    assert gate._covered_by("scripts/doctorlib.v2", "scripts/*v2") is False
    assert gate._covered_by("docs/v1.0", "docs/*.0") is False
    # 裸目录（无扩展名）→ 拒
    assert gate._covered_by("scripts/doctorlib", "scripts/*") is False
    assert gate._covered_by("scripts/doctorlib", "scripts/*.py") is False
    # 隐藏文件名（末段以点开头、无扩展名形状）→ 拒（任务末段形状守卫）
    assert gate._covered_by("scripts/.py", "scripts/*.py") is False
    assert gate._covered_by("scripts/.md", "scripts/*.md") is False
    # reg 末段尾巴不是扩展名形状、但任务末段恰好是扩展名形状并以该尾巴结尾 → 仍拒
    assert gate._covered_by("scripts/a.pyv2", "scripts/*v2") is False
    assert gate._covered_by("docs/a.md0", "docs/*0") is False
    # reg 末段尾巴无点（*py、*c、*d）：任务末段是扩展名形状也证明不了同段单文件 → 拒
    assert gate._covered_by("scripts/a.py", "scripts/*py") is False
    assert gate._covered_by("scripts/a.pyc", "scripts/*c") is False
    assert gate._covered_by("scripts/a.md", "scripts/*d") is False
    # reg 含 **（非收尾）→ 拒
    assert gate._covered_by("scripts/a.py", "scripts/*/**/x.py") is False
    assert gate._covered_by("scripts/a.py", "scripts/**/*.py") is False
    assert gate._covered_by("scripts/a.py", "scripts/**/x.py") is False
    # reg 末段无通配符（末段是字面段）：整串命中即覆盖（登记具体文件名）
    assert gate._covered_by("scripts/a.py", "scripts/a.py") is True
    assert gate._covered_by("scripts/a.py", "scripts/*.py/../a.py") is False

    # 端到端：登记 scripts/*v2 + 任务 scripts/doctorlib.v2 带 id/不带 id 均拒
    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("scripts/*v2",))])
    write_state(root, tasks=[task(touchset=("scripts/doctorlib.v2",), coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "不在条目" in r.stderr and "先改登记" in r.stderr, r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"

    root2 = tmp_path / "repo2"
    root2.mkdir()
    write_state(root2, tasks=[task(touchset=("scripts/doctorlib.v2",))])
    r = cli(root2, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "先登记冻结" in r.stderr, r.stderr


# ---------------------------------------------------------------------------
# 第六轮复审：A5（探针采样是错误思路）——30+ 组代表形态全 False，放行五组仍 True

A5_REPRESENTATIVE_FORMS = [
    # (任务项, 登记 glob) —— 复审清单形态：登记含中间 ** 段或 prefix 通配段，
    # 覆盖能力无法结构证明 → 必须 False（旧探针版按探针名误判 True）。
    # 同段单文件匹配（scripts/*.md × scripts/a.md 之类）属放行侧，不在此表。
    ("scripts/test_a.py", "scripts/**/test_*.py"),
    ("scripts/a.md", "scripts/**/*.md"),
    ("scripts/a.js", "scripts/**/a.js"),
    ("scripts/a.pyc", "scripts/**/*.pyc"),
    ("scripts/a.txt", "scripts/**/*.txt"),
    ("scripts/a.py", "scripts/**/[ab]*.py"),
    ("scripts/a.py", "scripts/**/a*.py"),
    ("scripts/v1.md", "scripts/**/v*.md"),
    ("scripts/ab.py", "scripts/**/??.py"),
    ("scripts/a.PY", "scripts/**/*.PY"),
    ("scripts/a.pyc", "scripts/**/a.pyc"),
    ("scripts/a.txt", "scripts/**/a.txt"),
    ("scripts/a.js", "scripts/**/*.js"),
    ("docs/test_x.md", "docs/**/test_*.md"),
    ("docs/a.md", "docs/**/*.md"),
    ("docs/a.js", "docs/**/a.js"),
    ("engine/coding/cli.py", "engine/**/cli.py"),
    ("engine/coding/cli.py", "engine/**/cli.*"),
    ("engine/coding/cli.py", "engine/**/*.py"),
    ("engine/coding/x.md", "engine/**/x.md"),
    ("a/b/c.py", "a/**/c.py"),
    ("a/b/c.py", "a/b/**/*.py"),
    ("a/b/c.py", "a/*/c.py"),
    ("scripts/doctorlib/x.py", "scripts/**/x.py"),
    ("scripts/doctorlib/x.py", "scripts/*/x.py"),
    ("scripts/doctorlib.v2/x.py", "scripts/*/x.py"),
    ("scripts/doctorlib", "scripts/*/x.py"),
    ("scripts/x.py", "scripts/*/*/x.py"),
    ("scripts/a/b/x.py", "scripts/**/**/x.py"),
    ("scripts/a.py", "scripts/*.py/*.py"),
    ("scripts/doctorlib", "scripts/*/[!s]*/**"),
    ("engine/coding", "engine/*/[!c]*/**"),
    ("x/y", "x/*/**"),
    ("a/b", "**/b/**"),
    ("a/b", "*/b/**"),
    ("scripts/doctorlib.v2", "scripts/*v2"),
    ("docs/v1.0", "docs/*.0"),
]


def test_a5_representative_forms_are_not_covered():
    """A5：oracle 判未覆盖而旧探针版判覆盖的代表形态（≥30 组），新实现全部 False。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert len(A5_REPRESENTATIVE_FORMS) >= 30
    wrong = [(t, r, gate._covered_by(t, r)) for t, r in A5_REPRESENTATIVE_FORMS
             if gate._covered_by(t, r) is not False]
    assert not wrong, f"仍判覆盖（逃逸）：{wrong}"


def test_allow_side_five_forms_still_true(tmp_path):
    """放行侧五组仍 True（字面前缀 + ** 与同段单文件匹配）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    for t, r in [("x", "x/**"), ("x/a.py", "x/**"), ("scripts/a.py", "scripts/*.py"),
                 ("scripts/doctorlib", "scripts/doctorlib/**"),
                 ("scripts/doctorlib/a", "scripts/doctorlib")]:
        assert gate._covered_by(t, r) is True, (t, r)

    root = tmp_path / "repo"
    root.mkdir()
    ledger = write_ledger(tmp_path / "ledger.json", [entry(touchset=("x/**",))])
    write_state(root, tasks=[task(touchset=("x",), coordination_id="CTR-0001")])
    assert claim_ok(root, ledger)["task_id"] == "t1"


def test_literal_overlap_is_bidirectional(tmp_path):
    """G18：字面重叠单向都不漏——`a` × `a/b` 与 `a/b` × `a` 都要判中。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    assert gate.overlaps(["a"], ["a/b"])
    assert gate.overlaps(["a/b"], ["a"])
    assert gate.overlaps(["a/b/c"], ["a"])
    assert gate.overlaps(["a"], ["a/b/c"])
    assert gate.overlaps(["a"], ["a"])
    # 反向不重叠不误判
    assert gate.overlaps(["a"], ["ab"]) == []
    assert gate.overlaps(["ab"], ["a"]) == []


def test_ledger_schema_mismatch_is_rejected(tmp_path):
    """G13：账本 schema 错 → 拒（不是跳过）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"schema": "nope/9", "entries": []}), encoding="utf-8")
    data, err = gate.load_ledger(ledger)
    assert data is None and err and "schema mismatch" in err
    msg = gate.claim_gate_error({"touchset": ["a.py"]}, ledger)
    assert msg and "schema mismatch" in msg
    # 顶层不是对象
    ledger.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    data, err = gate.load_ledger(ledger)
    assert data is None and err


def test_ledger_entries_not_a_list_is_rejected(tmp_path):
    """G14：entries 不是列表 → 拒。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"schema": "coordination-ledger/1", "entries": {}}),
                      encoding="utf-8")
    data, err = gate.load_ledger(ledger)
    assert data is None and err and "entries list" in err
    msg = gate.claim_gate_error({"touchset": ["a.py"]}, ledger)
    assert msg and "entries list" in msg


def test_unreadable_ledger_is_rejected_not_skipped(tmp_path):
    """G15：账本在位但不可读/解析失败 → 拒（fail-closed），绝不能静默跳过（V6 只放行「不存在」）。"""
    sys.path.insert(0, str(REPO / "engine"))
    from coding import coordination_gate as gate

    ledger = tmp_path / "ledger.json"
    ledger.write_text("{not json at all", encoding="utf-8")
    data, err = gate.load_ledger(ledger)
    assert data is None and err and "unreadable" in err
    msg = gate.claim_gate_error({"touchset": ["a.py"], "coordination_id": "CTR-0001"}, ledger)
    assert msg and "unreadable" in msg and "不放行" in msg
    # 端到端：claim 拒，任务不动
    root = tmp_path / "repo"
    root.mkdir()
    write_state(root, tasks=[task(coordination_id="CTR-0001")])
    r = cli(root, ledger, "claim", "r-ctr", "t1", expect=1)
    assert "账本" in r.stderr
    assert read_state(root)["tasks"][0]["status"] == "pending"

    # 对照：账本文件不存在才跳过
    data, err = gate.load_ledger(tmp_path / "missing.json")
    assert data is None and err is None
    assert gate.claim_gate_error({"touchset": ["a.py"]}, tmp_path / "missing.json") is None
