from __future__ import annotations

from datetime import datetime

from engine.core import Outcome, Verdict
from engine.ledger import Ledger
from engine.load import Scene
from engine.pipeline import decide

NOON = datetime(2026, 12, 9, 14, 0)


def _reason_of_rule(scene: Scene, rule_id: str) -> str:
    for rule in scene.rules:
        if rule["id"] == rule_id:
            return str(rule["reason"])
    raise AssertionError(f"规则表里没有 {rule_id}")


def _run(scene: Scene, ledger: Ledger, card: str, target: str, text: str, *,
         devices_on: set[str] | None = None) -> Outcome:
    result = decide(scene, ledger, card=card, target=target,
                    utterance=text, devices_on=devices_on or set(), now=NOON)
    assert isinstance(result, Outcome)
    return result


def test_denial_reason_comes_from_the_rule_table(scene: Scene,
                                                  ledger: Ledger) -> None:
    """三种拒绝，理由必须是规则表里那句话，一个字不许自己编。"""
    cases = [
        ("E1001", "hcl", "我取点盐酸", {"fume_hood"}, "R-05"),
        ("E1002", "hcl", "我取点盐酸", set(), "R-06"),
    ]
    for card, target, text, devices, rule_id in cases:
        out = _run(scene, ledger, card, target, text, devices_on=devices)
        assert out.verdict is Verdict.DENY
        assert out.rule == rule_id, text
        assert out.reasons == (_reason_of_rule(scene, rule_id),), text


def test_short_stock_reason_comes_from_the_rule_table(scene: Scene) -> None:
    empty = Ledger(scene, stock={"hcl": 0})
    out = _run(scene, empty, "E1002", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-07"
    assert out.reasons == (_reason_of_rule(scene, "R-07"),)


def test_every_denial_never_opens(scene: Scene) -> None:
    """三种拒绝都不许产生物理动作。"""
    cases = [
        (Ledger(scene), "E1001", "hcl", {"fume_hood"}),
        (Ledger(scene), "E1002", "hcl", set()),
        (Ledger(scene, stock={"hcl": 0}), "E1002", "hcl", {"fume_hood"}),
    ]
    for ledger, card, target, devices in cases:
        out = _run(scene, ledger, card, target, "我取点盐酸",
                   devices_on=devices)
        assert out.verdict is Verdict.DENY
        assert out.opens is False


def test_short_stock_is_not_partly_satisfied(scene: Scene) -> None:
    """取不动就是不动。拒绝时台账一个数都不许变。"""
    ledger = Ledger(scene, stock={"hcl": 0})
    out = _run(scene, ledger, "E1002", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-07"
    assert ledger.stock_of("hcl") == 0
