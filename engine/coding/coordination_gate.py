"""fleet claim 前置账本门（ADR-0076 D3 / V6，#169）。

口径来源（scripts/coordination.py 是 #164 正本，本分支基线里没有它，engine 也不能
反向依赖 scripts/，故按同口径复刻并注明出处；改口径两边同改）：
- SCHEMA = "coordination-ledger/1"；账本路径 env KAI_COORD_LEDGER 优先，否则
  ~/OpenBot/Shared/kai-team/coordination-ledger.json（= coordination.py default_ledger）。
- 逐条校验和：body 去 checksum 键 → json.dumps(ensure_ascii=False, sort_keys=True)
  → utf-8 → sha256 hexdigest 前 16 位（= coordination.py checksum）。
- 生成物豁免清单 GENERATED_PREFIXES 取值与 coordination.py 同名常量相同；豁免判法
  与正本 coordination.py overlaps 同口径——对原始触碰面串逐字 `startswith`，
  不做路径归一化、不做 rstrip 等值（所以裸目录名 `manual`／`boards` 不豁免，
  与正本一致；`manual/...` 才豁免）。
- 重叠判定对每一对触碰面取「正本逐字口径 ∪ scheduler 口径」：
  ① 正本 coordination.py overlaps 的逐字判法（x == y 或互为 "y/" 前缀，对原始串
     不剥前导 `./`、不归一化点段——`./scripts/x.py` 对 `.` 正本会拦，门侧同样拦）；
  ② fleet 的 scheduler.touchsets_overlap，只在至少一侧含通配或尾斜杠目录形态时启用
     （glob/尾斜杠/目录前缀，与同 run touchset 校验同一把尺；它内部会归一化，只可能
     更严不会更松）。纯字面路径只走 ①，与正本逐字口径完全一致，不替点段归一化。
     正本 overlaps 不认 fleet 的 glob，scheduler 又剥了前导 `./`，两边各取所长取并集。
- 根级 glob 兜底（gate 侧 fail-closed）：`scheduler._static_prefix` 对 `**`、`*`、
  `**/*.py` 这类无目录前缀的通配返回空串，而 touchsets_overlap 的四条判据都要求
  前缀非空，于是它们对账本任何条目都判不重叠、可整体绕过账本门。scheduler 是内核
  既有语义、别的调用方在用，本门不改它；只在 gate 侧先判根级 glob（静态前缀为空
  且有通配符）→ 与任何非空对侧触碰面保守判重叠。
- 「任务 touchset 落在登记面内」用结构证明判定（不借重叠粗尺、不采样、不猜任务项是
  文件还是目录——写死探针名去撞登记 glob 命中与否取决于探针名而非登记形状，缺陷
  A3/A5 的根因，已整体废弃）：
  · 登记 `prefix/**`：只有 prefix 各段都是字面段（无 `*`/`?`/`[...]`、无 `**`）且
    任务项以 prefix 为路径头部，才证明覆盖任务项整棵足迹；prefix 含任何通配段一律
    保守拒（提示先改登记为字面前缀 + `**`）。
  · 登记不跨子树且末段通配尾巴是文件扩展名形状（`scripts/*.py`、`test_*.py`）：
    只认单文件——reg 任一段不含 `**`、整串 `_glob_covers` 命中、reg 末段含通配且
    字面尾巴是扩展名形状、任务末段也带扩展名形状并以该尾巴结尾；裸目录一律拒。
  · 其余任何无法用上面两种形态证明的覆盖一律拒（登记是具体路径时要求相等或任务面
    是其子路径；两边都是通配只认同形，窄于登记的任务面也拒）。
- 账本条目一侧的 touchset 是登记时的具体相对路径（coordination.py register 已
  strip "/"）。
- 状态口径：正本 ACTIVE=registered/drafting/frozen/claimed/closing，终态
  closed/expired/released 不参与触碰面重叠；本门按任务卡口径只拦
  frozen/claimed/closing（带 id 时自己那条须 frozen/claimed）。

V6：账本文件不存在（未装账本的仓）→ 跳过校验，不影响既有流程。
账本在位但不可读 / schema 不符 → fail closed（拒绝 claim 并写清原因），
因为在位账本的门被旁路掉等于没有门。
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from . import scheduler

SCHEMA = "coordination-ledger/1"
# 生成物豁免：取值与 scripts/coordination.py GENERATED_PREFIXES 相同。
GENERATED_PREFIXES = ("docs/adr/README.md", "manual/", "boards/", "handoff/60-board/")
# 带 coordination_id 时条目须处于这两态之一（已冻结待派工 / 已认领在途）。
CTR_OK_STATUSES = ("frozen", "claimed")
# 进行中条目：触碰面与这些状态的条目重叠即拒（带 id 时自己那条除外）。
# 正本 ACTIVE=registered/drafting/frozen/claimed/closing；本门按任务卡口径只拦这三态；
# 终态 closed/expired/released 不参与重叠（与正本 cmd_check 只查 ACTIVE 一致）。
CTR_BLOCK_STATUSES = ("frozen", "claimed", "closing")


def default_ledger() -> Path:
    """账本路径口径同 coordination.py default_ledger：env 优先，否则 Shared 默认路径。"""
    env = os.environ.get("KAI_COORD_LEDGER")
    if env:
        return Path(env)
    return Path.home() / "OpenBot" / "Shared" / "kai-team" / "coordination-ledger.json"


def checksum(entry: dict) -> str:
    """逐条校验和复刻 coordination.py checksum：去 checksum 键、sort_keys、sha256[:16]。"""
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _norm_touch(p: str) -> str:
    """仅用于「落在登记面内」的包含判定（不用于重叠匹配与生成物豁免）。

    不剥前导 `./`：与正本 coordination.py overlaps 逐字口径一致（正本不归一化点段，
    `./scripts/x.py` 不等于 `scripts/x.py`，门侧也不替它相等）。不再剥尾部 `/**`——
    `scripts/**` 要保留通配语义交给 _glob_covers，否则会被误当成具体目录 `scripts`。"""
    return str(p).strip().replace("\\", "/").rstrip("/")


def _has_wild(s: str) -> bool:
    return any(ch in s for ch in "*?[")


def _is_generated(p: str) -> bool:
    """与正本 coordination.py overlaps 的豁免同口径：原始串逐字 startswith，只此一条。"""
    return str(p).startswith(GENERATED_PREFIXES)


def _root_glob(p: str) -> bool:
    """无目录前缀的通配（`**`、`*`、`**/*.py`、`?` 等）：scheduler._static_prefix 为空。

    这类通配可匹配任意路径；scheduler.touchsets_overlap 对空前缀不判重叠（内核既有
    语义，不在本门改它），gate 侧必须保守兜底，否则账本门可被 `**` 整体绕过。
    """
    s = str(p).strip().replace("\\", "/").rstrip("/")
    if not s or not _has_wild(s):
        return False
    return scheduler._static_prefix(s) == ""


def _literal_overlap(x: str, y: str) -> bool:
    """正本 coordination.py overlaps 的逐字判法（不含生成物豁免）：原始串比较，
    不剥前导 `./`、不归一化点段。`./scripts/x.py` × `.` 正本会拦，这里也拦。"""
    return x == y or x.startswith(y + "/") or y.startswith(x + "/")


def overlaps(a: list[str], b: list[str]) -> list[str]:
    """触碰面重叠：生成物豁免按正本逐字 startswith；根级 glob 保守判重叠；
    字面重叠按正本逐字口径；glob 与尾斜杠形态再交 scheduler（可能比正本更严）。

    口径说明（别读成「与正本逐字一致」）：**字面路径**这一路与正本 coordination.py
    overlaps 逐字一致（不剥前导 `./`、不归一化点段）；**glob 与尾斜杠形态**交
    scheduler.touchsets_overlap 归一化后判重叠，因此可能比正本更严——例如
    `docs/` × `docs/./guide.md` 正本不拦、门侧拦。方向是保守（只可能多拦，不会漏拦）。

    返回命中的 "x × y" 串列表（空＝不重叠）。a/b 任一串豁免清单前缀即跳过该串。
    """
    hits: list[str] = []
    for x in a:
        sx = str(x)
        if _is_generated(sx):
            continue
        for y in b:
            sy = str(y)
            if _is_generated(sy):
                continue
            nonempty_pair = bool(sx.strip()) and bool(sy.strip())
            if nonempty_pair and (_root_glob(sx) or _root_glob(sy)):
                # 根级 glob 与任何非空对侧保守判重叠（fail-closed）
                hits.append(f"{x} × {y}")
            elif _literal_overlap(sx, sy):
                # 正本逐字口径（缺陷 B：点段不归一化，正本拦的门侧必拦）
                hits.append(f"{x} × {y}")
            elif (_has_wild(sx) or _has_wild(sy) or sx.endswith("/") or sy.endswith("/")) \
                    and scheduler.touchsets_overlap([sx], [sy]):
                # 只有 glob 或尾斜杠目录形态才交 scheduler（它内部剥 ./ 归一化，只可能更严）；
                # 纯字面路径到此为止，与正本逐字口径完全一致，不替点段归一化。
                hits.append(f"{x} × {y}")
    return hits


def _glob_covers(pattern: str, path: str) -> bool:
    """路径段级 glob 匹配：每段 fnmatchcase（`*` 不跨 `/`），`**` 段匹配零或多段。"""
    pat = [seg for seg in _norm_touch(pattern).split("/") if seg]
    segs = [seg for seg in _norm_touch(path).split("/") if seg]
    memo: dict[tuple[int, int], bool] = {}

    def m(i: int, j: int) -> bool:
        key = (i, j)
        if key in memo:
            return memo[key]
        if i == len(pat):
            res = j == len(segs)
        elif pat[i] == "**":
            res = m(i + 1, j) or (j < len(segs) and m(i, j + 1))
        elif j == len(segs):
            res = False
        else:
            res = fnmatch.fnmatchcase(segs[j], pat[i]) and m(i + 1, j + 1)
        memo[key] = res
        return res

    return m(0, 0)


def _segments(p: str) -> list[str]:
    return [s for s in _norm_touch(p).split("/") if s]


def _last_segment(p: str) -> str:
    segs = _segments(p)
    return segs[-1] if segs else ""


def _literal_tail(seg: str) -> str:
    """glob 段里最后一个通配符之后的字面尾巴（`*.py` → `.py`；`*` / `?` / `[ab]` → ''；
    段内无通配符时返回整段，由调用方按「末段须含通配符」再筛）。"""
    idx = max((seg.rfind(ch) for ch in "*?["), default=-1)
    return seg[idx + 1:] if idx >= 0 else ""


def _is_extension_tail(tail: str) -> bool:
    """尾巴是否文件扩展名形状：`.` 开头 + 纯 ASCII 字母 ≥2 位（`.py`/`.md`/`.PY` 认；
    `v2`（无点）、`.0`（数字）、`.v2` 不认）。"""
    if len(tail) < 3 or not tail.startswith("."):
        return False
    ext = tail[1:]
    return ext.isascii() and ext.isalpha()


def _extension_tail(seg: str) -> str:
    """登记末段的字面尾巴能否把任务项钉成「同段单文件」。

    要求：末段本身含通配符（否则登记的是具体段，覆盖能力仍要看整串）且尾巴是扩展名
    形状。`*.py`/`test_*.py`/`[ab]*.py`/`??.py` 认；`*v2`（无点）、`*.0`（数字）、
    `*`（无尾巴）不认——`doctorlib.v2`、`v1.0` 这类带点目录名靠这一点挡在门外。
    """
    if not _has_wild(seg):
        return ""
    tail = _literal_tail(seg)
    return tail if _is_extension_tail(tail) else ""


def _task_file_shape(seg: str) -> str:
    """任务末段是否带扩展名形状（点前须有内容，`.github` 这类隐藏目录名不算）。"""
    idx = seg.rfind(".")
    if idx <= 0:
        return ""
    tail = seg[idx:]
    return tail if _is_extension_tail(tail) else ""


def _trailing_doublestar(e: str) -> bool:
    """登记 glob 以 `**` 段收尾（`**` 本身、`scripts/**`、`**/doctorlib/**`）。"""
    return e == "**" or e.endswith("/**")


def _subtree_covered(reg: str, t: str) -> bool:
    """登记 `prefix/**` 是否覆盖任务项整棵足迹：只认结构证明，不做任何采样。

    任务项的足迹＝它自己＋其下任意路径；能被证明全覆盖的登记形态只有一种：字面前缀
    ＋收尾 `**`，且任务项以该前缀为路径头部（收尾 `**` 才证明包住余下任意深度）。

    prefix 里只要有任何通配段（`*`、`?`、`[...]`、非收尾的 `**`）就一律拒：这类登记
    对任务项的覆盖能力无法用有限采样证明——写死探针名去撞登记 glob，命中与否取决于
    探针名（`__kai_probe__`/`.py`）而不是登记形状，缺陷 A3/A5 的根因就在这里。保守拒，
    提示先改登记为字面前缀 + `**`（如 `scripts/doctorlib/**`）。
    """
    pat = _segments(reg)
    if not pat or pat[-1] != "**":
        return False
    prefix = pat[:-1]
    if any(_has_wild(seg) for seg in prefix):
        return False
    tsegs = _segments(t)
    return len(tsegs) >= len(prefix) and tsegs[:len(prefix)] == prefix


def _single_file_proven(reg: str, t: str) -> bool:
    """登记（不跨子树的 glob）能否被证明覆盖任务项这一个单文件。

    登记侧约束（不靠后缀猜任务项是不是目录）：
    - reg 任一段含 `**` → 拒（跨子树，覆盖能力证明不了）；
    - 整串 `_glob_covers(reg, t)` 必须命中（`*` 不跨段）；
    - reg 末段必须含通配符且字面尾巴是文件扩展名形状（`*.py`、`test_*.py`、
      `[ab]*.py`、`??.py`、`*.PY`），把匹配钉在「同段单文件」上；
    - 任务末段也必须带扩展名形状并以该尾巴结尾——裸目录（无扩展名）一律拒。
    """
    pat = _segments(reg)
    if not pat or any("**" in seg for seg in pat):
        return False
    if not _glob_covers(reg, t):
        return False
    reg_tail = _extension_tail(pat[-1])
    if not reg_tail:
        return False
    t_last = _segments(t)[-1]
    return bool(_task_file_shape(t_last)) and t_last.endswith(reg_tail)


def _covered_by(task_item: str, entry_item: str) -> bool:
    """任务触碰面一项是否被某条登记触碰面覆盖（结构证明，不采样、不猜文件/目录）。

    语义只有一条：任务项的整棵足迹必须被登记项覆盖。无法证明的形态一律保守拒：

    - 登记是 glob 且以 `**` 收尾：字面前缀 + 收尾 `**` 且任务项以该前缀为头部才在面内
      （_subtree_covered）；prefix 含任何通配段一律拒。
    - 登记是 glob 但不跨子树：只认可证单文件（_single_file_proven：reg 不含 `**`、
      整串命中、末段通配尾巴是扩展名形状、任务末段也带扩展名形状并以该尾巴结尾）；
      裸目录与目录形态任务项一律拒，提示先改登记为字面前缀 + `**` 或具体路径。
    - 登记是具体路径：要求相等或任务面是其子路径；任务项是 glob 时其静态前缀须等于
      登记项或在其之下，根级 glob（前缀空）一律不算在面内。
    - 两边都是通配：只认同形（窄于登记的任务面也会被拒，需把登记改具体或同形）。
    """
    t = _norm_touch(task_item)
    e = _norm_touch(entry_item)
    if not t or not e:
        return t == e
    t_wild, e_wild = _has_wild(t), _has_wild(e)
    if e_wild:
        if t_wild:
            return t == e  # 两边都是通配：只认同形，其余保守拒
        if _trailing_doublestar(e):
            return _subtree_covered(e, t)
        return _single_file_proven(e, t)
    if not t_wild:
        return t == e or t.startswith(e + "/")
    prefix = scheduler._static_prefix(t)
    if not prefix:
        return False  # 根级 glob 比任何具体登记都宽
    return prefix == e or prefix.startswith(e + "/")


def load_ledger(path: Path) -> tuple[dict | None, str | None]:
    """读账本。返回 (data, error)：文件不存在 → (None, None) 表示跳过（V6）；
    在位但不可读/schema 不符/entries 非表 → (None, 错误串) 表示拒绝。"""
    if not path.exists():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # JSON 坏了门必须响，不能静默放行
        return None, f"coordination ledger unreadable at {path}: {exc!r}"
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        got = data.get("schema") if isinstance(data, dict) else type(data).__name__
        return None, f"coordination ledger schema mismatch at {path}: got {got!r}, expected {SCHEMA!r}"
    if not isinstance(data.get("entries"), list):
        return None, f"coordination ledger at {path} has no entries list"
    return data, None


def _active_overlaps(entries: list, touchset: list[str], exclude_id: str | None = None) -> list[str]:
    """任务 touchset 与账本 frozen/claimed/closing 条目重叠（exclude_id 指定的条目除外）。"""
    bad: list[str] = []
    for e in entries:
        if not isinstance(e, dict) or e.get("status") not in CTR_BLOCK_STATUSES:
            continue
        if exclude_id is not None and e.get("id") == exclude_id:
            continue
        hits = overlaps(touchset, [str(x) for x in (e.get("touchset") or [])])
        if hits:
            bad.append(f"{e.get('id')}（{e.get('status')}）：{'; '.join(hits)}")
    return bad


def claim_gate_error(task: dict[str, Any], ledger: Path | None = None) -> str | None:
    """claim 前置校验：过则 None（放行或跳过），拒则返回中文原因串（哪条、什么原因）。

    - 任务带 coordination_id：条目须存在、校验和正确、状态 frozen/claimed；任务
      touchset 每项须落在该条目登记的 touchset 面内；且仍须过「与其他进行中条目
      触碰面不重叠」（自己那条 id 除外）。
    - 未带：任务 touchset 与账本 frozen/claimed/closing 条目重叠（生成物豁免）即拒，
      提示先登记冻结。
    - 账本文件不存在：跳过（None）。幂等重放（已 running 再 claim）同样先过本门。
    """
    path = ledger or default_ledger()
    data, err = load_ledger(path)
    if err:
        return f"协调账本门拒绝 claim：{err}（账本在位但不可用，不放行；修账本或用 coordination.py check 定位）"
    if data is None:
        return None  # V6：未装账本的仓跳过

    entries = data["entries"]
    touchset = [str(x) for x in (task.get("touchset") or [])]
    cid = str(task.get("coordination_id") or "").strip()
    if cid:
        entry = next((e for e in entries if isinstance(e, dict) and e.get("id") == cid), None)
        if entry is None:
            return (f"协调账本门拒绝 claim：任务 coordination_id={cid} 在账本 {path} 中不存在"
                    f"（先用 coordination.py register 登记并 freeze，或去掉该字段）")
        if entry.get("checksum") != checksum(entry):
            return (f"协调账本门拒绝 claim：条目 {cid} 校验和不符（疑似手改账本，"
                    f"期望 {checksum(entry)}、账上 {entry.get('checksum')!r}）")
        if entry.get("status") not in CTR_OK_STATUSES:
            return (f"协调账本门拒绝 claim：条目 {cid} 状态是 {entry.get('status')!r}，"
                    f"须为 frozen/claimed（先 freeze 再派工）")
        own = [str(x) for x in (entry.get("touchset") or [])]
        outside = [t for t in touchset if not any(_covered_by(t, e) for e in own)]
        if outside:
            return (f"协调账本门拒绝 claim：任务触碰面 {', '.join(outside)} 不在条目 {cid} 登记的"
                    f"触碰面 {own} 内——先改登记（coordination.py 更新条目触碰面并重新 freeze），"
                    f"或收窄任务 touchset 到登记面内")
        bad = _active_overlaps(entries, touchset, exclude_id=cid)
        if bad:
            return ("协调账本门拒绝 claim：任务（coordination_id=" + cid + "）触碰面与账本其他进行中条目重叠——"
                    + "；".join(bad) + "。等先行条目收口，或先合并登记后再派工。")
        return None

    bad = _active_overlaps(entries, touchset, exclude_id=None)
    if bad:
        return ("协调账本门拒绝 claim：任务触碰面与账本进行中条目重叠——" + "；".join(bad)
                + "。请先登记冻结（coordination.py register 后 freeze，并把条目号填进任务 coordination_id），"
                  "或等先行条目收口后再派工。")
    return None
