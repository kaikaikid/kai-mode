#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the untracked kai-mode map atomically.

[RETIRED] ADR-0038 起 map.json 不再是组织层正本，项目地图唯一正本是 docs/projects-index.md；
本脚本只作历史件保留，不得再用于新增登记。

Only writes <KAI_AGENT_DATA_ROOT>/kai-mode/map.json (plus its lock, temporary
file, backup and receipts). It never writes a project repository or its
.ai/kai-mode.project.json.

Usage:
  python scripts/map-write.py register --id kai-vass-control --name Kai-vass \
    --path D:\\workspaces\\Kai-vass-Control --default-branch dev --dry-run --json
  python scripts/map-write.py unregister --id kai-vass-control --dry-run --json
  python scripts/map-write.py update --id kai-vass-control --guide .ai/README.md --dry-run --json
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCHEMA_PATH = ROOT / "schemas" / "map.schema.json"
REGION_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")


class MapWriteError(Exception):
    pass


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def default_map_path() -> Path:
    root = os.environ.get("KAI_AGENT_DATA_ROOT")
    if not root:
        raise MapWriteError("KAI_AGENT_DATA_ROOT is not set")
    return Path(root) / "kai-mode" / "map.json"


def git(repo: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, timeout=20, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def inside(repo: Path, rel: str) -> Path:
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel):
        raise MapWriteError(f"not a repository-relative path: {rel!r}")
    target = (repo / rel).resolve()
    try:
        target.relative_to(repo.resolve())
    except ValueError:
        raise MapWriteError(f"path escapes repository: {rel!r}")
    return target


def validate_doc(doc: dict) -> None:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise MapWriteError("jsonschema is required") from exc
    schema = load_json(SCHEMA_PATH)
    errors = sorted(Draft202012Validator(schema).iter_errors(doc),
                    key=lambda e: list(e.absolute_path))
    if errors:
        raise MapWriteError("schema validation failed: " + "; ".join(
            f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in errors[:5]))
    seen: set[str] = set()
    for region in doc["regions"]:
        rid = region["id"]
        if rid in seen:
            raise MapWriteError(f"duplicate region.id: {rid}")
        seen.add(rid)
        for alias in region.get("aliases", []):
            if alias in seen:
                raise MapWriteError(f"alias collision: {alias}")
            seen.add(alias)


@contextlib.contextmanager
def exclusive_lock(map_path: Path):
    map_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = Path(str(map_path) + ".lock")
    f = lock_path.open("a+b")
    locked = False
    try:
        f.write(b"0")
        f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        locked = True
        yield
    except OSError as exc:
        raise MapWriteError(f"map lock is busy: {lock_path}") from exc
    finally:
        if locked:
            try:
                f.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        f.close()


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        if os.name != "nt":
            try:
                dfd = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            except OSError:
                pass
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_backup(map_path: Path, empty_doc: dict) -> None:
    backup = Path(str(map_path) + ".bak")
    if map_path.is_file():
        shutil.copy2(map_path, backup)
    else:
        atomic_write(backup, json.dumps(empty_doc, ensure_ascii=False, indent=2) + "\n")


def write_receipt(map_path: Path, action: str, region_id: str, *, dry_run: bool,
                  changed: bool, region: dict | None, status: str) -> Path:
    receipts = map_path.parent / "map-write-receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = receipts / f"{stamp}-{action}-{region_id}.json"
    doc = {
        "timestamp": utc_now(),
        "hostname": socket.gethostname(),
        "action": action,
        "region_id": region_id,
        "map": str(map_path),
        "dry_run": dry_run,
        "changed": changed,
        "status": status,
        "region": region,
    }
    atomic_write(path, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    return path


def read_map(map_path: Path) -> dict:
    if not map_path.exists():
        return {"schema": "kai-map/1", "regions": []}
    try:
        doc = load_json(map_path)
    except (OSError, ValueError) as exc:
        raise MapWriteError(f"cannot parse existing map: {exc}") from exc
    if not isinstance(doc, dict):
        raise MapWriteError("existing map root is not an object")
    return doc


def region_from_args(a) -> dict:
    repo = Path(a.path).expanduser().resolve()
    if not repo.is_dir():
        raise MapWriteError(f"project path is not a directory: {repo}")
    if not REGION_ID_RE.fullmatch(a.id):
        raise MapWriteError(f"invalid region id: {a.id!r}")
    if not a.name.strip():
        raise MapWriteError("name must not be empty")

    actual_remote = git(repo, "remote", "get-url", "origin") or None
    if a.remote and a.remote != actual_remote:
        raise MapWriteError(f"remote mismatch: arg={a.remote!r} actual={actual_remote!r}")
    branch = a.default_branch or git(repo, "branch", "--show-current")
    if not branch:
        raise MapWriteError("default_branch is required (cannot detect current branch)")
    verified = git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}") or \
        git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}")
    if not verified:
        raise MapWriteError(f"default_branch does not exist: {branch}")

    instance_rel = a.instance
    guide_rel = a.guide
    instance = inside(repo, instance_rel)
    guide = inside(repo, guide_rel)
    if not instance.is_file():
        raise MapWriteError(f"instance file is missing: {instance}")
    if not guide.is_file():
        raise MapWriteError(f"guide file is missing: {guide}")

    channels = [x.strip() for x in (a.channels or "").split(",") if x.strip()]
    if not channels:
        try:
            cfg = load_json(instance)
            adapter = str((cfg.get("host") or {}).get("adapter") or "").strip()
            if adapter:
                channels = [adapter]
        except (OSError, ValueError):
            pass

    runtime = {"backend_python": None, "node": None, "deps": None}
    for key, value in (("backend_python", a.runtime_backend_python),
                       ("node", a.runtime_node), ("deps", a.runtime_deps)):
        if value:
            target = Path(value).expanduser()
            if not target.is_absolute():
                target = repo / target
            target = target.resolve()
            if key == "deps":
                if not target.is_dir():
                    raise MapWriteError(f"runtime deps directory is missing: {target}")
            elif not target.is_file():
                raise MapWriteError(f"runtime executable is missing: {target}")
            runtime[key] = str(target)

    return {
        "id": a.id,
        "name": a.name.strip(),
        "path": str(repo),
        "remote": actual_remote,
        "default_branch": branch,
        "instance": instance_rel,
        "guide": guide_rel,
        "runtime": runtime,
        "channels": channels,
        "trust": a.trust,
    }


def plan_register(map_path: Path, region: dict) -> tuple[dict, bool]:
    doc = read_map(map_path)
    found = next((r for r in doc.get("regions", []) if r.get("id") == region["id"]), None)
    if found is not None:
        if found.get("path") != region["path"]:
            raise MapWriteError(f"same id has a different path: {region['id']}")
        if found != region:
            raise MapWriteError(f"existing region differs; refusing to overwrite: {region['id']}")
        return doc, False
    if doc.get("regions"):
        raise MapWriteError("map already has content; refusing to overwrite it with a new region")
    doc["regions"].append(region)
    validate_doc(doc)
    return doc, True


def plan_unregister(map_path: Path, region_id: str) -> tuple[dict, bool]:
    doc = read_map(map_path)
    kept = [r for r in doc.get("regions", []) if r.get("id") != region_id]
    if len(kept) == len(doc.get("regions", [])):
        return doc, False
    doc["regions"] = kept
    validate_doc(doc)
    return doc, True


def plan_update(map_path: Path, region_id: str, guide_rel: str) -> tuple[dict, bool, dict]:
    if not isinstance(guide_rel, str) or not guide_rel.strip():
        raise MapWriteError("guide must not be empty")
    doc = read_map(map_path)
    region = next((r for r in doc.get("regions", []) if r.get("id") == region_id), None)
    if region is None:
        raise MapWriteError(f"region not found: {region_id}")
    guide_path = inside(Path(region["path"]), guide_rel)
    if not guide_path.is_file():
        raise MapWriteError(f"guide file is missing: {guide_path}")
    if region.get("guide") == guide_rel:
        return doc, False, region
    # Update exactly one field. Every other region field is left untouched.
    region["guide"] = guide_rel
    validate_doc(doc)
    return doc, True, region


def emit(a, *, ok: bool, changed: bool, action: str, region_id: str,
         region: dict | None, receipt: Path | None = None, error: str | None = None) -> int:
    doc = {
        "ok": ok,
        "action": action,
        "changed": changed,
        "dry_run": bool(a.dry_run),
        "map": str(default_map_path()),
        "receipt": str(receipt) if receipt else None,
        "region_id": region_id,
        "error": error,
    }
    if a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
    elif ok:
        print(f"{action}: changed={str(changed).lower()} map={doc['map']} receipt={doc['receipt']}")
    else:
        print(f"{action}: {error}", file=sys.stderr)
    return 0 if ok else 1


def run(a) -> int:
    map_path = default_map_path()
    action = a.command
    region_id = a.id
    region = None
    try:
        if action == "register":
            region = region_from_args(a)
            planned, changed = plan_register(map_path, region)
        elif action == "update":
            planned, changed, region = plan_update(map_path, region_id, a.guide)
        else:
            planned, changed = plan_unregister(map_path, region_id)
        if a.dry_run:
            receipt = write_receipt(map_path, action, region_id, dry_run=True,
                                    changed=changed, region=region, status="dry-run")
            return emit(a, ok=True, changed=changed, action=action, region_id=region_id,
                        region=region, receipt=receipt)
        with exclusive_lock(map_path):
            # Re-plan under the lock so a concurrent writer cannot be overwritten.
            if action == "register":
                planned, changed = plan_register(map_path, region)
            elif action == "update":
                planned, changed, region = plan_update(map_path, region_id, a.guide)
            else:
                planned, changed = plan_unregister(map_path, region_id)
            if changed:
                write_backup(map_path, {"schema": "kai-map/1", "regions": []})
                atomic_write(map_path, json.dumps(planned, ensure_ascii=False, indent=2) + "\n")
        receipt = write_receipt(map_path, action, region_id, dry_run=False,
                                changed=changed, region=region, status="written" if changed else "unchanged")
        return emit(a, ok=True, changed=changed, action=action, region_id=region_id,
                    region=region, receipt=receipt)
    except MapWriteError as exc:
        receipt = write_receipt(map_path, action, region_id, dry_run=bool(a.dry_run),
                                changed=False, region=region, status="error")
        return emit(a, ok=False, changed=False, action=action, region_id=region_id,
                    region=region, receipt=receipt, error=str(exc))
    except (OSError, ValueError) as exc:
        return emit(a, ok=False, changed=False, action=action, region_id=region_id,
                    region=region, error=str(exc))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("register")
    r.add_argument("--id", required=True)
    r.add_argument("--name", required=True)
    r.add_argument("--path", required=True)
    r.add_argument("--remote")
    r.add_argument("--default-branch")
    r.add_argument("--instance", default=".ai/kai-mode.project.json")
    r.add_argument("--guide", default=".ai/README.md")
    r.add_argument("--channels", help="comma-separated host adapter names; default: instance host.adapter")
    r.add_argument("--trust", choices=("trusted", "review-required"), default="review-required")
    r.add_argument("--runtime-backend-python")
    r.add_argument("--runtime-node")
    r.add_argument("--runtime-deps")
    u = sub.add_parser("unregister")
    u.add_argument("--id", required=True)
    up = sub.add_parser("update")
    up.add_argument("--id", required=True)
    up.add_argument("--guide", required=True)
    for sp in (r, u, up):
        sp.add_argument("--dry-run", action="store_true")
        sp.add_argument("--json", action="store_true")
    return p


def main() -> int:
    a = build_parser().parse_args()
    try:
        return run(a)
    except MapWriteError as exc:
        if a.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        else:
            print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
