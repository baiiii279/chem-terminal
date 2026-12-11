from __future__ import annotations

from datetime import datetime

from engine.core import Clarify, Outcome, Verdict
from engine.ledger import Ledger
from engine.load import Scene
from engine.pipeline import decide

NOON = datetime(2026, 12, 9, 14, 0)
NIGHT = datetime(2026, 12, 9, 23, 30)


def _run(scene: Scene, ledger: Ledger, card: str, target: str, text: str, *,
         devices_on: set[str] | None = None,
         now: datetime = NOON) -> Outcome:
    result = decide(scene, ledger, card=card, target=target,
                    utterance=text, devices_on=devices_on or set(), now=now)
    assert isinstance(result, Outcome)
    return result


def test_missing_qualification_denied(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1001", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-05"


def test_device_off_denied(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1002", "hcl", "我取点盐酸")
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-06"


def test_qualified_with_device_allowed(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1002", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.verdict is Verdict.ALLOW_WITH_LIMITS
    assert out.rule == "R-09"
    assert out.opens is True


def test_query_is_allowed_without_action(scene: Scene,
                                         ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1001", "hcl", "盐酸还剩多少")
    assert out.verdict is Verdict.ALLOW
    assert out.rule == "R-04"
    assert out.opens is False


def test_device_operation_allowed(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E2001", "centrifuge", "用一下离心机")
    assert out.verdict is Verdict.ALLOW_WITH_LIMITS
    assert out.rule == "R-10"


def test_visitor_cannot_enter(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E9001", "chem101", "我要进化学实验室")
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-05"


def test_teacher_enters_in_hours(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E3001", "chem101", "我要进化学实验室")
    assert out.verdict is Verdict.ALLOW
    assert out.rule == "R-11"


def test_teacher_enters_out_of_hours(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E3001", "chem101", "我要进化学实验室",
               now=NIGHT)
    assert out.verdict is Verdict.REQUIRE_CONFIRMATION
    assert out.rule == "R-08"


def test_unknown_card_denied(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E9999", "hcl", "我取点盐酸")
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-01"


def test_out_of_stock_denied(scene: Scene) -> None:
    empty = Ledger(scene, stock={"hcl": 0})
    out = _run(scene, empty, "E1002", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-07"


def test_unintelligible_returns_clarify(scene: Scene,
                                        ledger: Ledger) -> None:
    result = decide(scene, ledger, card="E1001", target="chem101",
                    utterance="我想请个假", now=NOON)
    assert isinstance(result, Clarify)
    assert result.question


def test_facts_are_visible_in_outcome(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1001", "hcl", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.facts["authz.qual_ok"].value is False
    assert out.facts["intent.target"].value == "hcl"
