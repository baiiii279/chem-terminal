from __future__ import annotations

import pytest

from engine.load import Scene
from engine.server import Terminal, build_terminal

KEYS = [
    "door.open", "door.lock", "cabinet.open", "cabinet.lock",
    "fume_hood.on", "autoclave.state", "centrifuge.state",
    "people.present",
]


def _values(on: str = "off") -> dict[str, object]:
    return {
        "door.open": "closed", "door.lock": "locked",
        "cabinet.open": "closed", "cabinet.lock": "locked",
        "fume_hood.on": on, "autoclave.state": "idle",
        "centrifuge.state": "idle", "people.present": [],
    }


@pytest.fixture
def terminal(scene: Scene) -> Terminal:
    t = build_terminal(scene)
    t.apply_state(_values(), ["E1002"])
    return t


def test_scene_payload_has_view_and_people(scene: Scene) -> None:
    t = build_terminal(scene)
    payload = t.scene_payload()
    assert payload["view"]["room"]["id"] == "chem101"
    assert any(p["card"] == "E1002" for p in payload["people"])


def test_apply_state_requires_every_key(scene: Scene) -> None:
    t = build_terminal(scene)
    del t.values["door.open"]
    with pytest.raises(ValueError, match="缺状态项"):
        t.apply_state({"cabinet.open": "open"}, [])


def test_partial_push_merges_instead_of_overwriting(scene: Scene) -> None:
    """场景只报自己动过的那一样，不该把别人改的盖掉。"""
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    t.apply_state({"cabinet.open": "open"})
    assert t.values["fume_hood.on"] == "on"
    assert t.values["cabinet.open"] == "open"
    assert t.people_present == ["E1002"]


def test_two_terminals_do_not_overwrite_each_other(scene: Scene) -> None:
    """A 端改门、B 端改通风橱，两边都不能丢。"""
    t = build_terminal(scene)
    t.apply_state(_values(), [])
    t.apply_state({"door.open": "open"})
    t.apply_state({"fume_hood.on": "on"})
    t.apply_state({"door.open": "closed"})
    assert t.values["fume_hood.on"] == "on"
    assert t.values["door.open"] == "closed"


def test_people_delta_merges_by_card(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(), [])
    t.apply_state({}, people_add=["E1001", "E1002", "E1001"])
    assert t.people_present == ["E1001", "E1002"]
    t.apply_state({}, people_remove=["E1001"])
    assert t.people_present == ["E1002"]
    t.apply_state({}, people_add=["E1002", "E2001"])
    assert t.people_present == ["E1002", "E2001"]


def test_people_present_value_is_derived_by_server(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(), [])
    t.apply_state({}, people_add=["E3001"])
    assert t.values["people.present"] == ["E3001"]
    t.apply_state({}, people_remove=["E3001"])
    assert t.values["people.present"] == []
    assert t.state_message()["people_present"] == []


def test_apply_state_accepts_full_set(terminal: Terminal) -> None:
    assert terminal.values["fume_hood.on"] == "off"
    assert terminal.required_state_keys() == KEYS


def test_request_returns_decision_and_command(terminal: Terminal) -> None:
    out = terminal.handle_request(card="E2001", target="fume_hood",
                                  utterance="开一下通风橱")
    assert out["decision"]["type"] == "decision"
    assert out["decision"]["verdict"] == "ALLOW_WITH_LIMITS"
    assert out["command"] is not None
    assert out["command"]["target"] == "fume_hood"
    assert out["command"]["state_key"] == "fume_hood.on"
    assert out["command"]["open"] is True


def test_consumable_command_targets_the_store(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    out = t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    assert out["decision"]["verdict"] == "ALLOW_WITH_LIMITS"
    assert out["command"]["target"] == "cabinet"
    assert out["command"]["state_key"] == "cabinet.open"


def test_allow_withdraws_one_from_the_ledger(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    assert t.ledger.stock_of("hcl") == 2
    t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    assert t.ledger.stock_of("hcl") == 1
    assert t.state_message()["stock"]["hcl"] == 1


def test_short_stock_is_denied_not_partly_filled(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    out = t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    assert out["decision"]["verdict"] == "DENY"
    assert out["decision"]["rule"] == "R-07"
    assert out["command"] is None
    assert t.ledger.stock_of("hcl") == 0


def test_query_never_touches_the_ledger(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    t.handle_request(card="E1002", target="hcl", utterance="盐酸还剩多少")
    assert t.ledger.stock_of("hcl") == 2


def test_denial_has_no_command(terminal: Terminal) -> None:
    out = terminal.handle_request(card="E1001", target="hcl",
                                  utterance="我取点盐酸")
    assert out["decision"]["verdict"] == "DENY"
    assert out["command"] is None


def test_clarify_is_not_a_verdict(terminal: Terminal) -> None:
    out = terminal.handle_request(card="E1001", target="hcl",
                                  utterance="我想请个假")
    assert out["decision"]["verdict"] == "CLARIFY"
    assert out["decision"]["rule"] is None
    assert out["command"] is None


def test_protocol_log_has_all_four_types(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="on"), ["E1002"])
    t.handle_request(card="E1002", target="hcl", utterance="我取点盐酸")
    kinds = {m["type"] for m in t.log}
    assert {"state", "request", "decision", "command"} <= kinds


def test_state_message_carries_stock(terminal: Terminal) -> None:
    msg = terminal.state_message()
    assert msg["type"] == "state"
    assert msg["stock"]["hcl"] == 2
    assert msg["people_present"] == ["E1002"]


def test_device_on_comes_from_state_not_words(scene: Scene) -> None:
    t = build_terminal(scene)
    t.apply_state(_values(on="off"), [])
    assert t.devices_on() == set()
    t.apply_state(_values(on="on"), [])
    assert t.devices_on() == {"fume_hood"}
