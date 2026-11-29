#!/usr/bin/env python3
"""G2 output-contract gate: mechanical checks and deterministic carrier routing.

This script never judges truth, evidence quality, diagrams, interaction need,
or product aesthetics. It only checks the written output contract.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

NEW_CONTRACT_REL = "roles/output-contract.md"
ENVELOPE_REL = "roles/envelope-header.md"
SUMMARY_REL = "roles/summary-convention.md"
OLD_POINTER_RELS = (
    "roles/output-routing.md",
    "core/skills/gold/references/output-contract.md",
)
BLOCK_RELS = (NEW_CONTRACT_REL, ENVELOPE_REL, SUMMARY_REL)
SKIP_DIRS = {"archive", "backups", ".git", ".claude", ".worktrees", "node_modules", "dist", "__pycache__"}
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".txt", ".py"}
BANNED = (
    re.compile(r"\bL[1-4]\b"),
    re.compile(r"\bA[0-6]\b"),
    re.compile(r"V1\.2\s*输出路由"),
    re.compile(r"载体八类"),
    re.compile(r"结论放末尾"),
    re.compile(r"俏皮话最后"),
    re.compile(r">\s*100\s*行\s*(?:=>|⇒|->|→)\s*HTML", re.I),
)
FAMILY_DECL = r"(?:人读|机读|总结体例|输出契约|输出路由|载体路由)"
DECL_RE = re.compile(
    rf"(?:本文件|本规范|本文|本页|本技能)[^\n]{{0,60}}{FAMILY_DECL}[^\n]{{0,20}}唯一家"
    rf"|{FAMILY_DECL}[^\n]{{0,30}}唯一家[：:]\s*(?:本文件|本规范|本文|本页|本技能)"
)
OUTPUT_SCAN_PATHS = (
    "AGENTS.md", "core/PLAYBOOK.md", "docs/prompt-spec.md", "roles/",
    "core/skills/principles/SKILL.md", "core/skills/gold/",
)
SHARED_OUTPUT_SCAN_PATHS = {"output-ladder.md", "TEAM.md", "decision-defaults.md"}
GEN_MARK_RE = re.compile(r"<!--\s*kai-[^>]*-->")
NEXT_STEP_RE = re.compile(r"(?m)^\s*(?:#{1,6}\s*)?(?:[-*+]\s*)?(?:\*\*)?下一步(?:规则|动作|步骤)(?:\*\*)?\s*(?:[:：]|$)")


def is_output_scan_path(rel: str, scope: str) -> bool:
    """Retired wording is meaningful only on output-related canonical paths."""
    if scope == "shared":
        return rel in SHARED_OUTPUT_SCAN_PATHS
    if scope == "agent":
        return rel == "AGENTS.md" or rel.endswith("/AGENTS.md")
    return any(rel == p or rel.startswith(p) for p in OUTPUT_SCAN_PATHS)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def norm_hash(text: str) -> str:
    """Normalize a principles copy: generation marks and frontmatter name line."""
    text = GEN_MARK_RE.sub("", text).strip()
    lines = []
    in_frontmatter = False
    for i, line in enumerate(text.splitlines()):
        if i == 0 and line.strip() == "---":
            in_frontmatter = True
            continue
        if in_frontmatter and line.strip() == "---":
            in_frontmatter = False
            continue
        if in_frontmatter and re.match(r"^name\s*:", line):
            continue
        lines.append(line.rstrip())
    return sha256_text("\n".join(lines).strip())


def iter_text_files(root: Path, skip_tests: bool = False):
    if not root.exists():
        return
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        # Negative examples in tests are intentional; only the retired-word
        # scan excludes them. Other checks keep seeing the rest of the tree.
        if skip_tests and "tests" in rel.parts:
            continue
        if p.name.startswith("CHANGELOG"):
            continue
        yield p, rel


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def is_generated(text: str) -> bool:
    return "<!-- kai-role" in text or "<!-- kai-gold" in text or "<!-- kai-specialist" in text


def load_blocks(repo: Path) -> dict[str, str]:
    blocks = {}
    for rel in BLOCK_RELS:
        p = repo / rel
        if p.is_file():
            blocks[rel] = read_text(p).strip()
    return blocks


def check_contract(args) -> int:
    repo = Path(args.repo).resolve()
    installed = Path(args.installed_copy).resolve() if args.installed_copy else None
    shared = Path(args.shared_root).resolve() if args.shared_root else None
    agent = Path(args.agent_root).resolve() if args.agent_root else None
    library = Path(args.library_root).resolve() if args.library_root else None
    violations: list[str] = []
    missing: list[str] = []
    diffs: list[str] = []
    fingerprints = {}

    # 1. Unique-family declarations and 3/7/8. New contract exists, UTF-8 <=4096.
    allowed = {
        NEW_CONTRACT_REL: ("人读", "输出契约", "输出"),
        ENVELOPE_REL: ("机读", "机器", "信封"),
        SUMMARY_REL: ("总结体例", "总结"),
    }
    for rel, kinds in allowed.items():
        p = repo / rel
        if not p.is_file():
            missing.append(rel)
            continue
        try:
            raw = p.read_bytes()
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            violations.append(f"{rel}: not UTF-8")
            continue
        if rel == NEW_CONTRACT_REL and len(raw) > 4096:
            violations.append(f"{rel}: {len(raw)} bytes > 4096")
        if "唯一家" not in text or not any(k in text for k in kinds):
            violations.append(f"{rel}: missing unique-family declaration")
        fingerprints[rel] = sha256_text(text.strip())
    # Live-text scopes: repo plus explicit shared/installed roots. The three
    # canonical files may declare their family in any scope; other live files
    # may not. Retired wording skips tests (negative examples are intentional).
    scopes = [(repo, "repo")]
    if shared:
        scopes.append((shared, "shared"))
    if installed:
        scopes.append((installed, "installed"))
    if agent:
        scopes.append((agent, "agent"))

    for scope_root, label in scopes:
        for p, rel0 in iter_text_files(scope_root):
            rel = rel0.as_posix()
            if rel in allowed:
                continue
            text = read_text(p)
            if is_generated(text):
                continue  # generated AGENTS copies are expected and fingerprinted below
            for m in DECL_RE.finditer(text):
                violations.append(f"{label}/{rel}: second unique-family declaration: {m.group(0)}")

    # 2. Retired wording / homonyms (tests are negative-example fixtures).
    for scope_root, label in scopes:
        for p, rel0 in iter_text_files(scope_root, skip_tests=True):
            rel = rel0.as_posix()
            if rel in {"scripts/output-contract.py", "scripts/doctor.py", "scripts/rolelib.py"}:
                continue
            if not is_output_scan_path(rel, label):
                continue
            text = read_text(p)
            for n, line in enumerate(text.splitlines(), 1):
                if "canon:allow-retired" in line:
                    continue
                for pat in BANNED:
                    if pat.search(line):
                        violations.append(f"{label}/{rel}:{n}: retired term {pat.pattern}")

    # 3. Old pointers exist and contain pointers only; no live references elsewhere.
    for old_rel in OLD_POINTER_RELS:
        p = repo / old_rel
        if not p.is_file():
            missing.append(old_rel)
        else:
            text = read_text(p).strip()
            if len(text) > 1200 or NEW_CONTRACT_REL not in text or "\n## " in text:
                violations.append(f"{old_rel}: must be a short pointer to {NEW_CONTRACT_REL}")
    for scope_root, label in scopes:
        for p, rel0 in iter_text_files(scope_root, skip_tests=True):
            rel = rel0.as_posix()
            if rel in OLD_POINTER_RELS or rel == "scripts/output-contract.py":
                continue
            if not is_output_scan_path(rel, label):
                continue
            for n, line in enumerate(read_text(p).splitlines(), 1):
                if "canon:allow-retired" in line:
                    continue
                for old in OLD_POINTER_RELS:
                    if old in line:
                        violations.append(f"{label}/{rel}:{n}: live old pointer {old}")

    # 4. Block fingerprints: generated AGENTS exactly once and ordered; others none.
    blocks = load_blocks(repo)
    if len(blocks) != len(BLOCK_RELS):
        for rel in BLOCK_RELS:
            if rel not in blocks:
                violations.append(f"missing shared block {rel}")
    for p, rel in iter_text_files(repo):
        text = read_text(p)
        generated = is_generated(text)
        if rel.as_posix() in BLOCK_RELS:
            continue  # the canonical block files are the home, not a copy
        counts = {r: text.count(block) for r, block in blocks.items() if block}
        if generated and rel.name == "AGENTS.md":
            for r in BLOCK_RELS:
                if counts.get(r, 0) != 1:
                    violations.append(f"{rel.as_posix()}: block {r} appears {counts.get(r, 0)} times (want 1)")
            positions = [text.find(blocks[r]) if r in blocks else -1 for r in BLOCK_RELS]
            if all(x >= 0 for x in positions) and not (positions[1] < positions[0] < positions[2]):
                violations.append(f"{rel.as_posix()}: shared block order must envelope -> output-contract -> summary")
            if len(blocks) == len(BLOCK_RELS):
                summary_pos = text.find(blocks[SUMMARY_REL])
                if summary_pos >= 0 and NEXT_STEP_RE.search(text[summary_pos + len(blocks[SUMMARY_REL]):]):
                    violations.append(f"{rel.as_posix()}: next-step rule appears after summary block")
        elif not generated:
            for r, count in counts.items():
                if count:
                    violations.append(f"{rel.as_posix()}: non-generated file copies block {r}")

    # Agent landings are generated AGENTS files too. Check them independently
    # from the repo copy: exactly one block each, envelope -> contract -> summary,
    # and no next-step rule after summary.
    if agent and len(blocks) == len(BLOCK_RELS):
        for p, rel0 in iter_text_files(agent, skip_tests=True):
            if rel0.name != "AGENTS.md":
                continue
            text = read_text(p)
            if not is_generated(text):
                continue
            label = "agent/" + rel0.as_posix()
            counts = {r: text.count(block) for r, block in blocks.items()}
            for r in BLOCK_RELS:
                if counts[r] != 1:
                    violations.append(f"{label}: block {r} appears {counts[r]} times (want 1)")
            positions = [text.find(blocks[r]) for r in BLOCK_RELS]
            if not (positions[1] < positions[0] < positions[2]):
                violations.append(f"{label}: shared block order must envelope -> output-contract -> summary")
            summary_pos = text.find(blocks[SUMMARY_REL])
            if summary_pos >= 0 and NEXT_STEP_RE.search(text[summary_pos + len(blocks[SUMMARY_REL]):]):
                violations.append(f"{label}: next-step rule appears after summary block")

    # 5. principles copies under explicit roots.
    source_principles = repo / "core/skills/principles/SKILL.md"
    if not source_principles.is_file():
        missing.append("core/skills/principles/SKILL.md")
    else:
        want = norm_hash(read_text(source_principles))
        for root in (library, agent, shared):
            if not root:
                continue
            for p in root.rglob("principles/SKILL.md"):
                rel = p.relative_to(root)
                if any(part in SKIP_DIRS for part in rel.parts):
                    continue
                if norm_hash(read_text(p)) != want:
                    diffs.append(f"principles copy drift: {p}")

    # 6b. Projection reproducibility: generated landings must be reproducible
    # from kai-mode canon. Re-render into a temp dir and compare the shared
    # contract blocks; a bot-side hand edit cannot pass this gate.
    if args.projection_check is False:
        do_projection = False
    elif args.projection_check is True:
        do_projection = True
    else:
        do_projection = bool(agent) and (repo / "scripts" / "render-roles.py").is_file()
    if agent and do_projection and len(blocks) == len(BLOCK_RELS):
        renderer = repo / "scripts" / "render-roles.py"
        if not renderer.is_file():
            diffs.append("projection renderer missing: scripts/render-roles.py")
        else:
            with tempfile.TemporaryDirectory(prefix="kai-projection-") as tmp:
                dest = Path(tmp)
                try:
                    p = subprocess.run(
                        [sys.executable, str(renderer), "--root", str(repo), "render",
                         "--host", "claude", "--skin", "guild", "--dest", str(dest),
                         "--with-primary"],
                        cwd=str(repo), capture_output=True, text=True,
                        encoding="utf-8", errors="replace",
                    )
                except (OSError, ValueError) as exc:
                    diffs.append(f"projection render failed: {exc}")
                else:
                    if p.returncode != 0:
                        diffs.append(f"projection render rc={p.returncode}: {(p.stderr or p.stdout or '').strip()[:300]}")
                    else:
                        rendered = {}
                        for f in dest.glob("*.md"):
                            txt = read_text(f)
                            if not is_generated(txt):
                                continue
                            for r in BLOCK_RELS:
                                if blocks[r] not in txt:
                                    diffs.append(f"projection/{f.name}: missing {r}")
                            rendered[f.name] = txt
                        expected_names = set(rendered)
                        if not expected_names:
                            diffs.append("projection renderer produced no generated contracts")
                        for f in expected_names:
                            txt = rendered[f]
                            for r in BLOCK_RELS:
                                if txt.count(blocks[r]) != 1:
                                    diffs.append(f"projection/{f}: {r} appears {txt.count(blocks[r])} times (want 1)")

    # 7. Canonical/install parity.
    parity = [
        NEW_CONTRACT_REL, ENVELOPE_REL, SUMMARY_REL, "roles/summary-slots.json",
        "core/skills/principles/SKILL.md", "core/skills/gold/SKILL.md",
        "roles/canon/coordinator.md", "roles/canon/writer.md",
        "scripts/rolelib.py", "scripts/output-contract.py",
    ]
    if installed:
        for rel in parity:
            src, dst = repo / rel, installed / rel
            if not src.is_file():
                missing.append(rel)
            elif not dst.is_file():
                missing.append(f"installed:{rel}")
            elif sha256_text(read_text(src)) != sha256_text(read_text(dst)):
                diffs.append(f"install drift: {rel}")

    report = {
        "ok": not violations and not missing and not diffs,
        "violations": violations,
        "missing": missing,
        "diffs": diffs,
        "fingerprints": fingerprints,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if report["ok"]:
            print("output-contract: PASS")
        else:
            print("output-contract: FAIL")
            for key in ("violations", "missing", "diffs"):
                for item in report[key]:
                    print(f"  [{key}] {item}")
    return 0 if report["ok"] else 1


class _HtmlAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.violations: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        self._check(tag, attrs)

    def handle_startendtag(self, tag: str, attrs) -> None:
        self._check(tag, attrs)

    def _check(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag == "script":
            self.violations.append("<script> is forbidden")
        url_attrs = {"src", "href", "action", "formaction", "poster", "cite", "data"}
        for key, value in attrs:
            key = key.lower()
            if value is None:
                continue
            if key.startswith("on"):
                self.violations.append(f"event attribute {key} is forbidden")
                continue
            if key == "srcdoc":
                self.violations.append("srcdoc is forbidden")
                continue
            if tag == "meta" and key == "http-equiv" and value.strip().lower() == "refresh":
                self.violations.append("meta http-equiv=refresh is forbidden")
                continue
            if key in url_attrs and value.strip():
                target = value.strip()
                if not (target.lower().startswith("data:") or target.startswith("#")):
                    self.violations.append(f"non-data/local {key}: {target}")


def audit_html_file(path: Path) -> list[str]:
    """Static pages: no script, external links, CSS import or remote url()."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    if not text.strip() or "\x00" in text:
        raise ValueError("empty or non-HTML file")
    parser = _HtmlAudit()
    parser.feed(text)
    parser.close()
    if re.search(r"@import\b", text, re.I):
        parser.violations.append("CSS @import is forbidden")
    for match in re.finditer(r"url\(\s*(['\"]?)(.*?)\1\s*\)", text, re.I | re.S):
        value = match.group(2).strip()
        if not (value.lower().startswith("data:") or value.startswith("#")):
            parser.violations.append(f"non-data CSS url(): {value}")
    return parser.violations


def route_contract(args) -> int:
    html_violations = None
    if args.html_file:
        if not args.static_page:
            result = {"error": "--html-file requires --static-page", "html_violations": []}
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(result["error"])
            return 2
        try:
            html_violations = audit_html_file(Path(args.html_file))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            result = {"error": f"invalid/unreadable HTML: {exc}", "html_violations": []}
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(result["error"])
            return 2
    reasons: list[str] = []
    carrier = "text"
    text_summary = False
    blocked = False
    if args.governance:
        bad = []
        if args.interactive:
            bad.append("interactive")
        if args.static_page:
            bad.append("static-html")
        if args.dataset:
            bad.append("data")
        if args.motion or args.explicit_video:
            bad.append("video")
        if bad:
            blocked = True
            reasons.append("governance blocks " + ", ".join(bad) + "; allowed text/table/diagram/chart")
            carrier = "text"
        else:
            if args.quantitative:
                carrier = "chart"; text_summary = True
            elif args.relations:
                carrier = "diagram"; text_summary = True
            elif args.items >= 3 and args.dimensions >= 2:
                carrier = "table"
            reasons.append("governance: evidence-only carrier; no interactive/static/video/data")
    elif args.motion and not args.explicit_video:
        reasons.append("motion requires explicit-video")
        result = {
            "depth": args.depth, "carrier": None, "delivery": None,
            "reasons": reasons, "text_summary_required": False, "blocked": False,
            "html_violations": html_violations,
        }
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("carrier=none delivery=none")
            print("reasons: " + "; ".join(reasons))
        return 2
    elif args.motion and args.explicit_video:
        carrier = "video"; text_summary = True
        reasons.append("motion + explicit-video")
    elif args.interactive:
        carrier = "interactive-html"
        reasons.append("interactive")
    elif args.dataset:
        carrier = "data"
        reasons.append("dataset")
    elif args.quantitative:
        carrier = "chart"; text_summary = True
        reasons.append("quantitative")
    elif args.relations:
        carrier = "diagram"; text_summary = True
        reasons.append("relations")
    elif args.items >= 3 and args.dimensions >= 2:
        carrier = "table"
        reasons.append("items>=3 and dimensions>=2")
    elif args.static_page:
        carrier = "static-html"
        reasons.append("static-page: no-script/no-network; inline CSS/SVG/data URLs only")
    else:
        reasons.append("default text")
    if args.lines > 100:
        reasons.append("lines>100")
    if args.depth == "D3":
        reasons.append("depth=D3")
    delivery = "file" if (args.lines > 100 or args.depth == "D3" or carrier in {"interactive-html", "static-html", "data", "video"}) else "inline"
    if blocked:
        delivery = "inline"
    result = {
        "depth": args.depth,
        "carrier": carrier,
        "delivery": delivery,
        "reasons": reasons,
        "text_summary_required": text_summary,
        "blocked": blocked,
        "html_violations": html_violations,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"carrier={carrier} delivery={delivery} text_summary={str(text_summary).lower()}")
        print("reasons: " + "; ".join(reasons))
    return 1 if (blocked or html_violations) else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    c.add_argument("--installed-copy")
    c.add_argument("--shared-root")
    c.add_argument("--agent-root")
    c.add_argument("--library-root")
    c.add_argument("--projection-check", action="store_true", default=None,
                   help="require re-render projection reproducibility (default: when renderer exists)")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=check_contract)
    r = sub.add_parser("route")
    r.add_argument("--depth", choices=("D0", "D1", "D2", "D3"), default="D0")
    r.add_argument("--lines", type=int, default=0)
    r.add_argument("--items", type=int, default=0)
    r.add_argument("--dimensions", type=int, default=0)
    for name in ("relations", "quantitative", "static-page", "interactive", "dataset", "motion", "explicit-video", "governance"):
        r.add_argument("--" + name, action="store_true")
    r.add_argument("--json", action="store_true")
    r.add_argument("--html-file", help="validate a static HTML file (requires --static-page)")
    r.set_defaults(func=route_contract)
    return p


def main() -> int:
    try:
        args = build_parser().parse_args()
        return int(args.func(args))
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"output-contract: parse/argument error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
