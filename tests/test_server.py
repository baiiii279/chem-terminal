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
    with pytest.raises(ValueError, match="缺状态项"):
        t.apply_state({"door.open": "closed"}, [])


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
