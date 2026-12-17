import importlib.util
from pathlib import Path
SCRIPT = Path(__file__).resolve().parents[1] / "dispatch_region.py"
spec = importlib.util.spec_from_file_location("dispatch_region", SCRIPT)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
REGIONS = [
    {"id": "kai-mode", "name": "kai-mode 框架仓", "path": "D:/x/kai-mode", "aliases": ["框架仓"]},
    {"id": "kai-vass", "name": "Kai-vass", "path": "D:/x/vass", "aliases": ["vass"]},
]
def test_explicit_region():
    pack = mod.build_pack("s", "region:kai-mode 修 doctor", REGIONS, True)
    assert pack["ok"] and pack["type"] == "kai.task.kai-mode" and pack["dry_run"] is True
def test_alias_dedupe_same_region():
    pack = mod.build_pack("框架仓", "kai-vass 的登录页", REGIONS, False)
    assert pack["ok"] and pack["region"] == "kai-vass"
def test_no_hit_and_multi_hit():
    assert mod.build_pack("天气", "聊聊天气", REGIONS, False)["ok"] is False
    assert mod.build_pack("region:kai-mode", "region:kai-vass", REGIONS, False)["ok"] is False
