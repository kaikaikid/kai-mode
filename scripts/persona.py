"""【v8 已退役·失败关闭】人格层校验与指纹（v7 的 roles/<persona>/*.json）。

v8 把人格内核并入角色指令 `roles/role-instructions/<person_id>.md`，记忆接口由
`roles/memory-bindings.json` 承接，v7 persona 层的 validate / fingerprint / list
子命令一并取消。本模块整模块退役，只保留失败关闭桩：旧调用一律抛错，
不返回空 dict、不返回「缺某目录」这类软失败，避免门禁假绿。

替代路径：角色身份 → roles/role-instructions/；记忆绑定 → roles/memory-bindings.json；
运行期装配 → scripts/render-roles.py prompt --profile <id>。
"""

from __future__ import annotations


RETIRED = True
RETIRED_MSG = (
    "persona 层已随 v8 退役：人格内核并入 roles/role-instructions/<person_id>.md，"
    "记忆接口见 roles/memory-bindings.json；validate/fingerprint/list 不再提供。"
)


class PersonaRetired(RuntimeError):
    """v7 persona 层的失败关闭异常。"""


def _retired(*_args, **_kwargs):
    """旧入口统一落到这里：调用即报错，不静默返回空值。"""
    raise PersonaRetired(RETIRED_MSG)


# 旧签名（persona_dir / load / fingerprint / validate / _depth_errors / cli）全部保留，
# 指向同一个桩——谁还在调，第一次调用就会炸出来。
persona_dir = load = fingerprint = validate = _depth_errors = cli = _retired


if __name__ == "__main__":
    import sys

    raise SystemExit(cli(sys.argv[1:]))
