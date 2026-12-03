#!/usr/bin/env python3
"""Installation-equivalence shared module (R4).

Deep module: every "is this copy equal to that source" question in the
install surface goes through this one place.

Consumers (all delegate here, no second implementation):
- scripts/output-contract.py — principles-copy ``norm_hash`` + install parity
- core/skills/set-kai-mode/scripts/magpie-sync.py — ``sha256``,
  ``payload_rules`` / ``payload_files`` / ``tree_digest``, host-face
  ``strip_generated`` copy compare
- scripts/doctorlib/checks_skills.py (install-sync gate) — tree compare
- scripts/plugin-check.py — content digests (CRLF-normalized file hash +
  plugin install-surface digest)

Two normalizations live here because the install surface has two kinds of
generated copies, and mixing them up is exactly the old red-in-one-gate /
green-in-another bug:
- ``principles_norm_hash``: output-contract parity for
  ``core/skills/principles/SKILL.md`` copies (strip ``<!-- kai-... -->``
  generation marks + frontmatter ``name:`` line, then hash).
- ``strip_generated_copy``: magpie host-face compare (strip zh-generator
  comment lines + ``name:`` lines, kept line-for-line otherwise).

File hashes come in two flavors on purpose:
- ``sha256_file_raw``: byte-identical compare (output-contract install
  parity, magpie payload compare).
- ``sha256_file_crlf``: CRLF-normalized compare (plugin digests must be
  stable across Windows / Linux checkouts).

Deletion test: delete this file and every consumer above must fail loudly
(``ImportError``) instead of silently falling back to a local copy. If a
caller keeps working after this file is gone, it has grown a second home
again — that is the bug returning.
"""

from __future__ import annotations

import hashlib
import json
import os
import re

# Output-contract parity: generation marks in principles copies.
PRINCIPLES_GEN_MARK_RE = re.compile(r"<!--\s*kai-[^>]*-->")

# Magpie host-face parity: zh-generator marker (build-skills-zh.py writes
# "改它没用" comments into host copies; landing compare ignores them).
ZH_MARKER = "build-skills-zh.py"

PAYLOAD_LAYOUT_REL = os.path.join("manifests", "package-layout.json")
PAYLOAD_DEFAULT = {
    "exclude_dirs": ("__pycache__", ".pytest_cache", "tests"),
    "exclude_suffixes": (".pyc", ".pyo"),
}


# ── hashes ────────────────────────────────────────────────────────────────
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file_raw(path: str) -> str:
    """Byte-identical file hash (install parity / payload compare)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_file_crlf(path: str) -> str:
    """CRLF-normalized file hash (plugin digests, Windows-proof).

    Same chunking/normalization as the historical plugin-check so existing
    lock digests do not drift: 64 KiB chunks, ``CRLF -> LF`` per chunk.
    """
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk.replace(bytes((13, 10)), bytes((10,))))
    return h.hexdigest()


# ── copy normalizations ───────────────────────────────────────────────────
def principles_norm_hash(text: str) -> str:
    """Normalize a principles copy the output-contract way, then hash.

    Generation marks are stripped and the frontmatter ``name:`` line is
    dropped (localized copies rename themselves); everything else —
    including body wording — still counts.
    """
    text = PRINCIPLES_GEN_MARK_RE.sub("", text).strip()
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


def strip_generated_copy(text: str, marker: str = ZH_MARKER) -> str:
    """Normalize a host-face copy the magpie way: drop generator comment
    lines and ``name:`` lines, keep everything else line-for-line."""
    return "\n".join(
        line for line in text.splitlines()
        if marker not in line and not line.startswith("name: ")
    )


# ── payload surface (what counts as "installed") ───────────────────────────
def payload_rules_for_root(root: str) -> dict:
    """Install-surface exclude rules for a repo root.

    Single home: ``manifests/package-layout.json`` ``host_payload`` section;
    repos without the manifest fall back to the default (skip tests/ +
    caches). Mirrors the historical magpie-sync rule so lock/compare
    behavior does not drift.
    """
    path = os.path.join(root, PAYLOAD_LAYOUT_REL)
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            hp = (data or {}).get("host_payload") or {}
            dirs = hp.get("exclude_dirs")
            sufs = hp.get("exclude_suffixes")
            if isinstance(dirs, list) and isinstance(sufs, list):
                return {"exclude_dirs": tuple(str(x) for x in dirs),
                        "exclude_suffixes": tuple(str(x) for x in sufs)}
        except (OSError, ValueError):
            pass
    return {"exclude_dirs": tuple(PAYLOAD_DEFAULT["exclude_dirs"]),
            "exclude_suffixes": tuple(PAYLOAD_DEFAULT["exclude_suffixes"])}


def payload_files(root: str, rules: dict | None = None) -> dict:
    """Install-surface file map: ``{rel_posix: abs_path}``.

    Skips excluded dirs (tests/, caches) and excluded suffixes, and never
    follows / records symlinks. Permission errors propagate — callers
    decide blocked-vs-red, this module never swallows a read failure.
    """
    rules = rules or PAYLOAD_DEFAULT
    dirs_ex = set(rules.get("exclude_dirs") or ())
    suf_ex = tuple(rules.get("exclude_suffixes") or ())
    out = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in dirs_ex]
        for name in files:
            if name.endswith(suf_ex):
                continue
            p = os.path.join(base, name)
            if not os.path.islink(p):
                out[os.path.relpath(p, root).replace(os.sep, "/")] = p
    return out


def tree_digest(root: str, rules: dict | None = None) -> str:
    """Stable digest of a whole install surface: rel path + per-file hash."""
    h = hashlib.sha256()
    for rel, p in sorted(payload_files(root, rules).items()):
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(bytes.fromhex(sha256_file_raw(p)))
        h.update(b"\0")
    return h.hexdigest()


def compare_file_maps(a: dict, b: dict, sha_fn=sha256_file_raw) -> tuple:
    """Compare two ``payload_files`` maps.

    Returns ``(differing, missing_in_b, extra_in_b)`` — all sorted rel
    paths. Hash reads go through ``sha_fn`` so callers pick raw vs
    normalized semantics in one place.
    """
    differing = sorted(rel for rel in set(a) & set(b) if sha_fn(a[rel]) != sha_fn(b[rel]))
    missing = sorted(set(a) - set(b))
    extra = sorted(set(b) - set(a))
    return differing, missing, extra


# ── plugin install-surface digest ─────────────────────────────────────────
def plugin_digest_for_dir(plugin_dir: str, exclude_dirs=None,
                          exclude_suffixes=(".pyc", ".pyo")) -> str:
    """Plugin install-surface digest (plugin-check parity).

    Sorted walk over relative path + CRLF-normalized file hash — identical
    to the historical ``plugin-check.plugin_digest`` so existing lock files
    do not drift.
    """
    excl_d = set(exclude_dirs) if exclude_dirs is not None else {"tests", "__pycache__", ".pytest_cache"}
    excl_s = tuple(exclude_suffixes or ())
    rows = []
    for base, dirs, files in os.walk(plugin_dir):
        dirs[:] = sorted(d for d in dirs if d not in excl_d)
        for fn in sorted(files):
            if fn.endswith(excl_s):
                continue
            p = os.path.join(base, fn)
            rel = os.path.relpath(p, plugin_dir).replace("\\", "/")
            rows.append((rel, sha256_file_crlf(p)))
    h = hashlib.sha256()
    for rel, digest in rows:
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(digest.encode("ascii"))
        h.update(b"\0")
    return h.hexdigest()
