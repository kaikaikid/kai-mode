"""round-exchange 契约自洽性回归：schema ↔ 契约正本 ↔ 飞轮实际消费键三方对齐。

纯文件操作，不写真库/正本。对应 references/round-exchange-contract.md v1.0。
"""

import importlib.util
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SCRIPT = BASE / "scripts" / "dna_flywheel.py"
SCHEMA_PATH = BASE / "references" / "round-exchange.schema.json"
CONTRACT_PATH = BASE / "references" / "round-exchange-contract.md"
RUN_CONTRACT_PATH = BASE / "references" / "run-contract.md"

# 飞轮 _round_records 与 evaluate by_subfield 实际读取的键（契约不得声明其不消费的必填字段）
FLYWHEEL_REQUIRED_KEYS = {"asset_id", "subfield_key", "human_allele_id", "ai_allele_id", "verdict"}
FLYWHEEL_OPTIONAL_KEYS = {"replaced_by_allele_id"}


def _load():
    spec = importlib.util.spec_from_file_location("dna_flywheel_contract", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def test_schema_and_contract_files_exist():
    assert SCHEMA_PATH.is_file(), "缺少 round-exchange.schema.json"
    assert CONTRACT_PATH.is_file(), "缺少 round-exchange-contract.md"
    schema = _schema()
    assert schema["$id"].endswith("round-exchange.schema.json")
    assert "v1.0" in schema["title"]
    assert "v1.0" in CONTRACT_PATH.read_text(encoding="utf-8")


def test_schema_required_keys_match_flywheel_consumption():
    """契约声明的必填/可选集必须与飞轮真实消费集逐字相等，不许多也不许少。"""
    schema = _schema()
    top_required = set(schema["required"])
    assert top_required == {"round_id", "locus_key", "records", "flywheel_connected"}

    record = schema["$defs"]["record"]
    declared_required = set(record["required"])
    declared_all = set(record["properties"])

    assert declared_required == FLYWHEEL_REQUIRED_KEYS
    assert declared_all == FLYWHEEL_REQUIRED_KEYS | FLYWHEEL_OPTIONAL_KEYS


def test_minimal_contract_record_drives_evaluate(tmp_path, capsys):
    """按 schema 必填集构造的最小记录必须能被飞轮 evaluate 跑通——证明契约字段无冗余、无缺失。"""
    schema = _schema()
    required = schema["$defs"]["record"]["required"]
    record = {
        "asset_id": "a1",
        "subfield_key": "support",
        "human_allele_id": "texture-002",
        "ai_allele_id": "texture-002",
        "verdict": "confirmed",
    }
    assert set(required) <= set(record)

    payload = {
        "round_id": "round-012",
        "locus_key": "support",
        "records": [record],
        "flywheel_connected": True,
    }
    f = tmp_path / "round.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    mod = _load()
    rc = mod.main(["evaluate", "--round-file", str(f)])
    out = json.loads(capsys.readouterr().out)

    assert rc == 0
    assert out["round_id"] == "round-012"
    metrics = out["artifacts"][0]["metrics"]
    assert metrics["samples"] == 1
    assert metrics["tp"] == 1
    sf = metrics["by_subfield"]["support"]
    assert sf["samples"] == 1 and sf["confirmed"] == 1


def test_optional_key_is_consumed(tmp_path, capsys):
    """契约声明的唯一可选字段必须真实反映到分账，否则应从契约中删掉。"""
    payload = {
        "round_id": "round-013",
        "locus_key": "support",
        "records": [
            {
                "asset_id": "a1",
                "subfield_key": "support",
                "human_allele_id": "texture-003",
                "ai_allele_id": "texture-002",
                "verdict": "rejected",
                "replaced_by_allele_id": "texture-003",
            }
        ],
        "flywheel_connected": True,
    }
    f = tmp_path / "round.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    mod = _load()
    assert mod.main(["evaluate", "--round-file", str(f)]) == 0
    out = json.loads(capsys.readouterr().out)
    sf = out["artifacts"][0]["metrics"]["by_subfield"]["support"]
    assert sf["rejected"] == 1
    assert sf["rejected_with_replacement"] == 1


def test_null_semantics_are_declared_and_hold(tmp_path, capsys):
    """契约的 null 语义必须与实现一致：两侧 null 都不丢样本。"""
    payload = {
        "round_id": "round-014",
        "locus_key": "support",
        "records": [
            {
                "asset_id": "a1",
                "subfield_key": "support",
                "human_allele_id": None,
                "ai_allele_id": "texture-002",
                "verdict": "pending",
            },
            {
                "asset_id": "a2",
                "subfield_key": "support",
                "human_allele_id": "texture-003",
                "ai_allele_id": None,
                "verdict": "pending",
            },
        ],
        "flywheel_connected": True,
    }
    f = tmp_path / "round.json"
    f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    mod = _load()
    assert mod.main(["evaluate", "--round-file", str(f)]) == 0
    metrics = json.loads(capsys.readouterr().out)["artifacts"][0]["metrics"]
    assert metrics["samples"] == 2, "records 长度必须等于 samples，null 不得触发丢弃"


def test_contract_is_not_declared_external_again():
    """防回退：契约正本已随插件分发，run-contract 不得再写「外置依赖 / 未随仓分发」。"""
    text = RUN_CONTRACT_PATH.read_text(encoding="utf-8")
    assert "外置依赖" not in text
    assert "未随仓分发" not in text
    assert "round-exchange-contract.md" in text
    assert SCHEMA_PATH.name in text


def test_two_contracts_reference_each_other():
    """两个方向的契约必须互指，避免再次出现悬空契约。"""
    run_text = RUN_CONTRACT_PATH.read_text(encoding="utf-8")
    exchange_text = CONTRACT_PATH.read_text(encoding="utf-8")
    assert "run-contract.md" in exchange_text
    assert "round-exchange-contract.md" in run_text
    assert re.search(r"round-exchange", run_text) and re.search(r"run-contract", exchange_text)


def test_schema_validates_a_good_payload_and_rejects_bad_ones():
    """schema 本体可判真假（缺 jsonschema 依赖时跳过，不污染 CI）。"""
    try:
        import jsonschema
    except ImportError:
        return

    schema = _schema()
    good = {
        "round_id": "round-001",
        "locus_key": "texture",
        "records": [
            {
                "asset_id": "a1",
                "subfield_key": "texture",
                "human_allele_id": None,
                "ai_allele_id": None,
                "verdict": None,
            }
        ],
        "flywheel_connected": True,
    }
    jsonschema.validate(good, schema)

    bad_round = dict(good, round_id="round_001")
    assert not jsonschema.Draft202012Validator(schema).is_valid(bad_round)

    bad_verdict = json.loads(json.dumps(good))
    bad_verdict["records"][0]["verdict"] = "accepted"
    assert not jsonschema.Draft202012Validator(schema).is_valid(bad_verdict)

    orphan_replacement = json.loads(json.dumps(good))
    orphan_replacement["records"][0].update(
        {"verdict": "confirmed", "replaced_by_allele_id": "texture-003"}
    )
    assert not jsonschema.Draft202012Validator(schema).is_valid(orphan_replacement)
