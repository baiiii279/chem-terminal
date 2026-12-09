from __future__ import annotations

from typing import Any

from engine.core import Verdict


def _cmp(fact_value: object, op: str, value: object) -> bool:
    if op == "eq":
        return fact_value == value
    if op == "neq":
        return fact_value != value
    if op == "gte":
        return isinstance(fact_value, int | float) and fact_value >= value  # type: ignore[operator]
    if op == "lte":
        return isinstance(fact_value, int | float) and fact_value <= value  # type: ignore[operator]
    if op == "in":
        return fact_value in value  # type: ignore[operator]
    raise ValueError(f"未知比较符：{op}")


def evaluate(rules: list[dict[str, Any]],
             facts: dict[str, object]) -> tuple[dict[str, Any], Verdict]:
    for rule in rules:
        cond = rule["when"]
        name = str(cond["fact"])
        if name not in facts:
            raise KeyError(f"规则 {rule['id']} 引用了不存在的事实：{name}")
        if _cmp(facts[name], str(cond["op"]), cond.get("value")):
            return rule, Verdict(str(rule["verdict"]))
    raise RuntimeError("规则表没有兜底规则")
