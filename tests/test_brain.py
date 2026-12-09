from __future__ import annotations

from engine.brain import read
from engine.load import Scene


def test_take_consumable(scene: Scene) -> None:
    intent = read("我取点盐酸", scene)
    assert intent.understood is True
    assert intent.action == "take_consumable"
    assert intent.target == "hcl"


def test_query_beats_take(scene: Scene) -> None:
    intent = read("盐酸还剩多少", scene)
    assert intent.action == "query_stock"
    assert intent.target == "hcl"


def test_enter_space(scene: Scene) -> None:
    intent = read("我要进化学实验室", scene)
    assert intent.action == "enter_space"
    assert intent.target == "chem101"


def test_use_device(scene: Scene) -> None:
    intent = read("用一下离心机", scene)
    assert intent.action == "use_device"
    assert intent.target == "centrifuge"


def test_unknown_phrase_is_not_understood(scene: Scene) -> None:
    intent = read("我想请个假", scene)
    assert intent.understood is False
    assert intent.action is None


def test_action_without_object_is_not_understood(scene: Scene) -> None:
    intent = read("我取点东西", scene)
    assert intent.understood is False
