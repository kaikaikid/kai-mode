#!/usr/bin/env bash
# 系统默认解释器解析（一个规则一个家，engine/bin/* 启动器共用）。
# 红线：必须跑在系统默认环境，不能跑在宿主 agent 的私有 runtime 上——私有 runtime 形如
# .../<AgentHome>/<Agent>/<ver>/runtime/python311/python.exe，带版本号，宿主一升级就失效，
# 而且在 agent 会话里它排在 PATH 首位，直接 `python` 就会拿到它。
# 解析顺序：KAI_PYTHON → PYTHON（仅当指向非私有路径）→ OS 安装位 → PATH 中第一个非私有候选。
kai_python() {
  local p d c
  for p in "${KAI_PYTHON:-}" "${PYTHON:-}"; do
    [ -n "$p" ] || continue
    case "$p" in *Marvis*|*marvis*|*/runtime/python*) continue ;; esac
    if [ -x "$p" ]; then printf '%s\n' "$p"; return 0; fi
  done
  for p in "${LOCALAPPDATA:-}/Programs/Python/Python312/python.exe" "/c/Python312/python.exe" \
           "/usr/bin/python3" "/usr/local/bin/python3"; do
    if [ -x "$p" ]; then printf '%s\n' "$p"; return 0; fi
  done
  local IFS=:
  for c in python3 python; do
    for d in $PATH; do
      [ -n "$d" ] || continue
      case "$d" in *Marvis*|*marvis*|*/runtime/python*) continue ;; esac
      if [ -x "$d/$c" ]; then printf '%s\n' "$d/$c"; return 0; fi
      if [ -x "$d/$c.exe" ]; then printf '%s\n' "$d/$c.exe"; return 0; fi
    done
  done
  printf 'kai: no system python found; set KAI_PYTHON to a system interpreter\n' >&2
  return 1
}
