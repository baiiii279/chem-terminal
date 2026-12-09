from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "src" / "engine"

BANNED = (
    "试剂", "通风橱", "离心机", "灭菌锅", "实验室", "盐酸", "丙酮",
    "氢氧化钠", "硫酸铜", "柜", "门禁", "开锁",
    "take_consumable", "query_stock", "enter_space", "use_device",
    "hcl", "naoh", "acetone", "cuso4", "fume_hood", "autoclave",
    "centrifuge", "chem101",
)


def test_engine_has_no_domain_words() -> None:
    offenders: list[str] = []
    for path in ENGINE.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for word in BANNED:
            if word in text:
                offenders.append(f"{path.name}: {word}")
    assert offenders == [], f"引擎里出现了领域词：{offenders}"
