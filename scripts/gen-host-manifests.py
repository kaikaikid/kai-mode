#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate host manifests from registry.json (ADR-0054 T8).

registry.json is the only source for plugin metadata. Host-specific manifest
paths live in adapters/host-paths.json, never in this script.

Usage:
  python scripts/gen-host-manifests.py --check   # report drift, exit 1 if any
  python scripts/gen-host-manifests.py --apply   # write generated manifests
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY_REL = "registry.json"
HOST_PATHS_REL = "adapters/host-paths.json"
SEMVER = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9")


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def _semver_ok(v):
    if not isinstance(v, str) or v.count(".") != 2:
        return False
    parts = v.split(".")
    return all(p.isdigit() for p in parts)


def build_outputs(root):
    """Return {relpath: text}; raises SystemExit on invalid source data."""
    reg_path = os.path.join(root, REGISTRY_REL)
    host_path = os.path.join(root, *HOST_PATHS_REL.split("/"))
    try:
        reg = _read_json(reg_path)
        host = _read_json(host_path)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"gen-host-manifests: 读不出源：{exc}")
    if not isinstance(reg, dict) or reg.get("schema") != "kai-mode-registry/1":
        raise SystemExit("gen-host-manifests: registry.json schema 不是 kai-mode-registry/1")
    plugins = reg.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        raise SystemExit("gen-host-manifests: registry.json 缺 plugins[]")
    name = reg.get("name")
    owner = reg.get("owner")
    if not isinstance(name, str) or not name:
        raise SystemExit("gen-host-manifests: registry.json 缺 name")
    if not isinstance(owner, dict) or not isinstance(owner.get("name"), str):
        raise SystemExit("gen-host-manifests: registry.json 缺 owner.name")
    marketplace_rel = host.get("marketplace")
    manifests = host.get("plugin_manifests")
    if not isinstance(marketplace_rel, str) or not isinstance(manifests, dict) or not manifests:
        raise SystemExit("gen-host-manifests: adapters/host-paths.json 缺 marketplace 或 plugin_manifests")

    market_plugins = []
    outputs = {}
    for p in plugins:
        if not isinstance(p, dict):
            raise SystemExit(f"gen-host-manifests: plugins[] 含非对象 {p!r}")
        pname = p.get("name")
        src = p.get("source")
        version = p.get("version")
        desc = p.get("description")
        display = p.get("displayName") or pname
        if not isinstance(pname, str) or not pname:
            raise SystemExit(f"gen-host-manifests: 插件缺 name：{p!r}")
        if not isinstance(src, str) or not src.startswith("./"):
            raise SystemExit(f"gen-host-manifests: {pname} 的 source 必须是 ./<目录>")
        if not _semver_ok(version):
            raise SystemExit(f"gen-host-manifests: {pname} 的 version 不是 semver：{version!r}")
        if not isinstance(desc, str) or not desc.strip():
            raise SystemExit(f"gen-host-manifests: {pname} 缺 description")
        market_plugins.append({
            "name": pname,
            "displayName": display,
            "source": src,
            "description": desc,
        })
        manifest = {
            "name": pname,
            "version": version,
            "description": desc,
            "author": {"name": owner["name"]},
        }
        for rel in manifests.values():
            if not isinstance(rel, str) or not rel:
                raise SystemExit("gen-host-manifests: plugin_manifests 的路径必须是非空字符串")
            outputs[os.path.normpath(os.path.join(src, rel))] = _dump(manifest)
    outputs[marketplace_rel] = _dump({"name": name, "owner": owner, "plugins": market_plugins})
    return outputs


def main() -> int:
    ap = argparse.ArgumentParser(description="从 registry.json 生成宿主清单")
    ap.add_argument("--root", default=ROOT_DEFAULT)
    ap.add_argument("--check", action="store_true", help="只报漂移，不写盘")
    ap.add_argument("--apply", action="store_true", help="写盘（默认动作）")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    outputs = build_outputs(root)
    drift = []
    for rel, text in sorted(outputs.items()):
        p = os.path.join(root, *rel.replace("\\", "/").split("/"))
        old = None
        try:
            with open(p, encoding="utf-8", newline="") as f:
                old = f.read()
        except OSError:
            pass
        if old != text:
            drift.append(rel)
            if not args.check:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
    if args.check:
        if drift:
            print("gen-host-manifests: DRIFT")
            for rel in drift:
                print(f"  {rel}")
            return 1
        print("gen-host-manifests: PASS")
        return 0
    print(f"gen-host-manifests: wrote {len(drift)} file(s)")
    for rel in drift:
        print(f"  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
