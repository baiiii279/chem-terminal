from __future__ import annotations

from datetime import datetime

from engine.core import Clarify, Outcome, Verdict
from engine.ledger import Ledger
from engine.load import Scene
from engine.pipeline import decide

NOON = datetime(2026, 12, 9, 14, 0)


def _run(scene: Scene, ledger: Ledger, card: str, target: str, text: str, *,
         devices_on: set[str] | None = None) -> Outcome:
    result = decide(scene, ledger, card=card, target=target,
                    utterance=text, devices_on=devices_on or set(), now=NOON)
    assert isinstance(result, Outcome)
    return result


def test_click_wins_over_words(scene: Scene, ledger: Ledger) -> None:
    """话里说的是盐酸，点的是氢氧化钠。判定必须按氢氧化钠走。

    学生A 只有基础安全资格。若话里说的赢了，会因缺危化品资格被拒；
    点的赢了才放行。所以这条的结论本身就是证据。
    """
    out = _run(scene, ledger, "E1001", "naoh", "我取点盐酸",
               devices_on={"fume_hood"})
    assert out.facts["intent.target"].value == "naoh"
    assert out.verdict is Verdict.ALLOW_WITH_LIMITS
    assert out.rule == "R-09"


def test_words_cannot_smuggle_a_target(scene: Scene,
                                       ledger: Ledger) -> None:
    """话里说什么不许把对象换掉。同一个点击对象，说不同的话都指向它。"""
    for text in ("我取点盐酸", "拿一瓶", "领一瓶"):
        out = _run(scene, ledger, "E1001", "naoh", text,
                   devices_on={"fume_hood"})
        assert out.facts["intent.target"].value == "naoh", text
        assert out.verdict is Verdict.ALLOW_WITH_LIMITS, text


def test_unknown_target_is_denied(scene: Scene, ledger: Ledger) -> None:
    out = _run(scene, ledger, "E1001", "gold", "我取点盐酸")
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-02"


def test_no_action_clarifies_even_with_target(scene: Scene,
                                              ledger: Ledger) -> None:
    result = decide(scene, ledger, card="E1001", target="hcl",
                    utterance="我想请个假", now=NOON)
    assert isinstance(result, Clarify)


def test_action_target_mismatch_is_denied(scene: Scene,
                                           ledger: Ledger) -> None:
    out = _run(scene, ledger, "E3001", "hcl", "用一下离心机")
    assert out.facts["intent.kind_matches"].value is False
    assert out.verdict is Verdict.DENY
    assert out.rule == "R-03"
