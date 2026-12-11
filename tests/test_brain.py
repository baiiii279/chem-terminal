from __future__ import annotations

from engine.brain import read_action
from engine.load import Scene


def test_take_consumable_action(scene: Scene) -> None:
    assert read_action("我取点盐酸", scene) == "take_consumable"


def test_query_beats_take(scene: Scene) -> None:
    assert read_action("盐酸还剩多少", scene) == "query_stock"


def test_enter_space_action(scene: Scene) -> None:
    assert read_action("我要进化学实验室", scene) == "enter_space"


def test_use_device_action(scene: Scene) -> None:
    assert read_action("用一下离心机", scene) == "use_device"


def test_unknown_phrase_yields_no_action(scene: Scene) -> None:
    assert read_action("我想请个假", scene) is None


def test_action_only_never_returns_a_target(scene: Scene) -> None:
    """理解层只出动作。对象从哪来不是它的事。"""
    assert read_action("我取点盐酸", scene) == "take_consumable"
    assert read_action("盐酸还剩多少", scene) == "query_stock"
