#!/usr/bin/env python3
"""cast-route 的薄封装：按四域选成员，把本仓场景卡拼进任务，再交给中央库的 cast.py 执行。

只做四件事：找 cast.py、按域选成员、拼任务、原样转发退出码。
不复制上游成员表与场景机制；找不到 cast.py 时按缺件三格报，不静默降级。

用法：
    python scripts/route.py --list
    python scripts/route.py <域> <场景> <目录> "<任务>" [--model M] [--effort E] [--dry-run]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
MEMBERS_REL = Path("references") / "members.json"
ROLES_SCENES_REL = Path("roles") / "scenes"
TASK_SUFFIX = ".task.md"

DOMAINS = ("warrior", "druid", "hunter", "paladin")
SCENES = ("plan", "check", "work", "review", "ask")
RET_NEED_CONFIG = 4


def _fail(what: str, where: str, who: str, code: int = RET_NEED_CONFIG) -> int:
    """缺件三格：缺什么／卡在哪一步／要谁拍。"""
    print(f"缺什么：{what}", file=sys.stderr)
    print(f"卡在哪一步：{where}", file=sys.stderr)
    print(f"要谁拍：{who}", file=sys.stderr)
    return code


def load_members(path: Path | None = None) -> dict:
    target = path or (SKILL_DIR / MEMBERS_REL)
    with target.open(encoding="utf-8") as fh:
        return json.load(fh)


def candidate_members(conf: dict, domain: str) -> list[str]:
    """域内候选：只留本机已装的，顺序照配置。"""
    installed = [str(x).strip() for x in conf.get("installed", []) if str(x).strip()]
    order = conf.get("domains", {}).get(domain, {}).get("members", [])
    return [m for m in order if m in installed]


def scene_dir() -> Path | None:
    """仓根的 roles/scenes/：从技能目录逐级上溯取第一个存在的，不写死父级层数。"""
    for base in (SKILL_DIR, *SKILL_DIR.parents):
        cand = base / ROLES_SCENES_REL
        if cand.is_dir():
            return cand
    return None


def scene_card(scene: str) -> Path:
    """场景元数据卡 roles/scenes/{scene}.md：十键 frontmatter，说这一趟走哪条路。"""
    root = scene_dir()
    base = root if root is not None else SKILL_DIR / ROLES_SCENES_REL
    return base / f"{scene}.md"


def scene_task(scene: str) -> Path:
    """场景正文卡 roles/scenes/{scene}.task.md：怎么干。进 prompt 的只有这张。"""
    root = scene_dir()
    base = root if root is not None else SKILL_DIR / ROLES_SCENES_REL
    return base / f"{scene}{TASK_SUFFIX}"


def scene_meta(scene: str) -> dict[str, str]:
    """只读元数据卡 frontmatter 的顶层 `key: value`；不引 yaml，缺件返回空表。"""
    card = scene_card(scene)
    if not card.is_file():
        return {}
    meta: dict[str, str] = {}
    inside = False
    for line in card.read_text(encoding="utf-8").splitlines():
        if line.strip() == "---":
            if inside:
                break
            inside = True
            continue
        if inside and ":" in line and not line[:1].isspace():
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip()
    return meta


def _library_via_magpie_sync() -> Path | None:
    """沿用本仓既有的一条发现链（magpie-sync.find_library），不另立硬路径。"""
    # 布局两态：装机库内 SKILL_DIR 在 <库>/skills/<名>（parents[1]＝库根）；
    # 仓内正本 R5 起在 apps/skills/<名>（parents[2]＝仓根）。两处都试、先命中先用。
    script = None
    for base in SKILL_DIR.parents:
        for holder in ("set-kai-mode-home", "set-kai-mode"):
            cand = base / "skills" / holder / "scripts" / "magpie-sync.py"
            if cand.is_file():
                script = cand
                break
        if script is not None:
            break
    if script is None:
        return None
    try:
        spec = importlib.util.spec_from_file_location("_kai_magpie_sync", script)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        found = mod.find_library()
    except Exception:
        return None
    return Path(found) if found else None


def cast_candidates(explicit: str | None) -> list[Path]:
    """cast.py 解析顺序：显式参数 → KAI_AGENT_CAST → MAGPIE_LIBRARY/MAGPIE_HOME → 中央库发现链。"""
    out: list[Path] = []
    if explicit:
        out.append(Path(explicit))
    env_cast = os.environ.get("KAI_AGENT_CAST", "").strip()
    if env_cast:
        out.append(Path(env_cast))
    lib = os.environ.get("MAGPIE_LIBRARY", "").strip()
    if lib:
        root = Path(lib)
        out.append(root / "skills" / "agent-cast" / "cast.py")
        out.append(root / "agent-cast" / "cast.py")
    home = os.environ.get("MAGPIE_HOME", "").strip()
    if home:
        root = Path(home)
        out.append(root / "data" / "library" / "skills" / "agent-cast" / "cast.py")
        out.append(root / "library" / "skills" / "agent-cast" / "cast.py")
    skills_dir = _library_via_magpie_sync()
    if skills_dir is not None:
        out.append(skills_dir / "agent-cast" / "cast.py")
    return [p for p in out if p.exists()]


def build_task(scene: str, task: str) -> tuple[str, Path]:
    tcard = scene_task(scene)
    card_text = tcard.read_text(encoding="utf-8").strip() if tcard.is_file() else ""
    body = f"{card_text}\n\n=== 本次票面任务 ===\n{task.strip()}\n"
    return body, tcard


def write_task_file(body: str) -> Path:
    fd, name = tempfile.mkstemp(prefix="cast-route-", suffix=".md", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(body)
    return Path(name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="route.py",
        description="按四域把任务派给本机已装的另一个 AI 助手（薄封装，本体是中央库的 agent-cast）。",
    )
    parser.add_argument("--list", action="store_true", help="只列四域映射与场景卡，不派活")
    parser.add_argument("domain", nargs="?", help="warrior / druid / hunter / paladin")
    parser.add_argument("scene", nargs="?", help="plan / check / work / review / ask")
    parser.add_argument("workdir", nargs="?", help="对方动手的目录（work 场景须是干净副本）")
    parser.add_argument("task", nargs="?", help="任务正文；给的是文件路径时读文件")
    parser.add_argument("--to", dest="member", help="指定成员，跳过按域选人")
    parser.add_argument("--model", help="本仓不钉模型，默认不传（走 cast.py 里配的默认）；只有团长点名时才传，且先跑 cast.py models <成员> 取清单确认，禁止自猜型号")
    parser.add_argument("--effort", help="思考强度 low/medium/high")
    parser.add_argument("--diff", action="store_true", help="审改动时附未提交变更")
    parser.add_argument("--cast", help="cast.py 路径（默认按环境变量解析）")
    parser.add_argument("--dry-run", action="store_true", help="只打印将执行的命令，不真派")
    args = parser.parse_args(argv)

    conf = load_members()

    if args.list:
        for domain in DOMAINS:
            members = candidate_members(conf, domain)
            why = conf.get("domains", {}).get(domain, {}).get("why", "")
            print(f"{domain}\t{why}\t-> {', '.join(members) or '(无可用成员)'}")
        lanes = []
        for scene in SCENES:
            lane = scene_meta(scene).get("call", "-")
            lanes.append(f"{scene}[{lane}]" + ("" if scene_task(scene).is_file() else "(缺正文)"))
        print(f"scenes\t{', '.join(lanes)}")
        return 0

    missing = [name for name, val in (("domain", args.domain), ("scene", args.scene)) if not val]
    if missing:
        return _fail(
            f"缺参数：{', '.join(missing)}",
            "解析命令行",
            "调用者补参数（--list 可看可选值）",
            1,
        )

    domain = str(args.domain)
    scene = str(args.scene)
    if domain not in DOMAINS:
        return _fail(f"未知域 `{domain}`", "选域", "调用者改用 " + " / ".join(DOMAINS), 1)
    if scene not in SCENES:
        return _fail(f"未知场景 `{scene}`", "选场景", "调用者改用 " + " / ".join(SCENES), 1)
    if scene_dir() is None:
        return _fail(
            "找不到 roles/scenes/ 目录",
            "读场景正文卡",
            f"维护者确认本技能在仓内（当前技能目录：{SKILL_DIR}）",
        )
    if not scene_task(scene).is_file():
        return _fail(
            f"场景正文卡缺失：{scene_task(scene)}",
            "读场景正文卡",
            "维护者补 roles/scenes/" + scene + TASK_SUFFIX,
        )
    meta_call = scene_meta(scene).get("call", "")
    if meta_call and meta_call != domain:
        print(
            f"注意：元数据卡 roles/scenes/{scene}.md 写 call: {meta_call}，本次派的是 {domain}；照命令行执行。",
            file=sys.stderr,
        )

    members = candidate_members(conf, domain)
    member = args.member or (members[0] if members else "")
    if not member:
        return _fail(
            f"域 `{domain}` 在本机没有可用成员",
            "选成员",
            "团长在库侧装一个受支持的助手（cast.py member 或 setup），再改 references/members.json",
        )
    installed = [str(x) for x in conf.get("installed", [])]
    if member not in installed:
        return _fail(
            f"成员 `{member}` 不在已装名单里",
            "选成员",
            "维护者先跑 cast.py show 核对，再改 references/members.json",
            1,
        )

    if not args.task:
        return _fail("缺任务正文", "包任务", "调用者补第三／第四个参数", 1)
    raw = Path(args.task)
    task_text = raw.read_text(encoding="utf-8") if raw.is_file() else str(args.task)

    body, card = build_task(scene, task_text)
    workdir = str(Path(args.workdir or ".").resolve())

    cast_py = cast_candidates(args.cast)
    if not cast_py and not args.dry_run:
        return _fail(
            "找不到中央库的 cast.py",
            "解析本体",
            "团长设 KAI_AGENT_CAST 或 MAGPIE_LIBRARY，或用 --cast 指路",
        )
    cast_path = str(cast_py[0]) if cast_py else "<cast.py>"

    effort = args.effort or str(conf.get("effort", {}).get(scene) or conf.get("effort", {}).get("default") or "")
    model = args.model or str(conf.get("models", {}).get(member) or "")

    task_file = write_task_file(body)
    cmd = [sys.executable, cast_path, "run", scene, workdir, str(task_file), "--to", member]
    if model:
        cmd += ["--model", model]
    if effort:
        cmd += ["--effort", effort]
    if args.diff:
        cmd += ["--diff"]

    if args.dry_run:
        print(json.dumps(
            {
                "domain": domain,
                "scene": scene,
                "member": member,
                "cast": cast_path,
                "card": str(card),
                "card_meta": str(scene_card(scene)),
                "card_task": str(scene_task(scene)),
                "workdir": workdir,
                "argv": cmd,
            },
            ensure_ascii=False,
            indent=2,
        ))
        task_file.unlink(missing_ok=True)
        return 0

    print(f"派给：{member}｜场景：{scene}｜域：{domain}", file=sys.stderr)
    print(f"场景卡：{card}", file=sys.stderr)
    try:
        return subprocess.call(cmd)
    finally:
        task_file.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
