"""记忆服务路径解析（memory.paths 的读端）。

设计约束（迁移单 plan-hindsight-into-kaimode.md §3.4-3）：
- 仓内不存运行数据，路径只在 `engine/memory/memory.paths` 写一次。
- 任何模块（含 `hindsight/fts/` 下的脚本）都必须经这里取路径，禁止再写死 `D:\\kaikaikid\\tools\\...`。
- 文件缺失或键缺失时给内置兜底，保证单独拷走一个脚本也能跑，不至于 ImportError。

用法：
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # engine/memory
    import memory_paths
    db = memory_paths.fts_index()
"""
from __future__ import annotations

import os
from pathlib import Path

PATHS_FILE_NAME = "memory.paths"
ENV_PATHS = "KAI_MEMORY_PATHS"
ENV_VENV = "KAI_HINDSIGHT_VENV"

DEFAULTS = {
    "pg0_instance": "hindsight-512",
    "pg0_instances_root": r"D:\kaikaikid\data\kai-mode\memory\pg0\instances",
    "pg0_data_dir": r"D:\kaikaikid\data\kai-mode\memory\pg0\instances\hindsight-512\data",
    "fts_index": r"D:\kaikaikid\data\kai-mode\memory\fts.sqlite3",
    "ledger_archive": r"D:\kaikaikid\data\kai-mode\memory\ledger-retired.db",
    "tokens_archive": r"D:\kaikaikid\data\kai-mode\memory\tokens.retired.json",
    "backup_root": r"D:\kaikaikid\data\kai-mode\memory\backup-20261201",
    "trails_log": r"D:\kaikaikid\data\kai-mode\memory\trails.log",
    "venv": r"D:\kaikaikid\tools\hindsight-venv",
}

_CACHE: dict[str, str] | None = None


def paths_file() -> Path:
    """返回实际读取的 memory.paths 路径（不保证存在）。"""
    override = os.environ.get(ENV_PATHS)
    if override:
        return Path(override).expanduser()
    return Path(__file__).resolve().parent / PATHS_FILE_NAME


def load(force: bool = False) -> dict[str, str]:
    """解析 memory.paths → dict；缺失项用 DEFAULTS 兜底。结果按文件 mtime 缓存。"""
    global _CACHE
    if _CACHE is not None and not force:
        return dict(_CACHE)

    data = dict(DEFAULTS)
    f = paths_file()
    try:
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                data[key] = value
    except OSError:
        pass  # 文件不在就全走兜底

    venv_override = os.environ.get(ENV_VENV)
    if venv_override:
        data["venv"] = venv_override

    _CACHE = dict(data)
    return data


def get(key: str, default: str | None = None) -> str | None:
    return load().get(key, default)


def _path(key: str) -> Path:
    return Path(get(key) or DEFAULTS[key])


def pg0_instance() -> str:
    return get("pg0_instance") or DEFAULTS["pg0_instance"]


def pg0_instances_root() -> Path:
    return _path("pg0_instances_root")


def pg0_data_dir() -> Path:
    return _path("pg0_data_dir")


def fts_index() -> Path:
    return _path("fts_index")


def fts_index_dir() -> Path:
    """fts.sqlite3 所在目录（旧代码按目录用）。"""
    return fts_index().parent


def ledger_archive() -> Path:
    return _path("ledger_archive")


def tokens_archive() -> Path:
    return _path("tokens_archive")


def backup_root() -> Path:
    return _path("backup_root")


def venv() -> Path:
    return _path("venv")


def trails_log() -> Path:
    """跨项目端点账本（trails）：单次发布之外的经验写这里，仓内只放单项目账本。"""
    return _path("trails_log")


def database_url() -> str:
    """Hindsight 的 DATABASE_URL：pg0://<实例名>。"""
    return f"pg0://{pg0_instance()}"


if __name__ == "__main__":  # 自检：打印解析结果与文件是否真实存在
    import json

    resolved = load()
    out = {
        "paths_file": str(paths_file()),
        "paths_file_exists": paths_file().exists(),
        "resolved": resolved,
        "exists": {
            "pg0_data_dir": pg0_data_dir().exists(),
            "fts_index": fts_index().exists(),
            "venv": venv().exists(),
            "trails_log": trails_log().exists(),
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
