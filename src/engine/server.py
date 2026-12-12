from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from engine.audit import Chain
from engine.core import Clarify, ObjectKind, Outcome
from engine.executor import Executor
from engine.ledger import Ledger
from engine.load import Scene
from engine.pipeline import decide

VERDICT_CLARIFY = "CLARIFY"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass
class Terminal:
    scene: Scene
    ledger: Ledger = field(init=False)
    chain: Chain = field(init=False)
    executor: Executor = field(init=False)
    values: dict[str, object] = field(init=False)
    people_present: list[str] = field(init=False)
    log: list[dict[str, Any]] = field(init=False)
    _seq: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self.ledger = Ledger(self.scene)
        self.chain = Chain(b"terminal-key")
        self.executor = Executor(self.ledger, self.chain)
        self.values = {}
        self.people_present = []
        self.log = []
        for entry in self.scene_state_items():
            self.values[str(entry["id"])] = entry.get("initial")

    def scene_state_items(self) -> list[dict[str, Any]]:
        return self.scene.scene_state_items()

    def required_state_keys(self) -> list[str]:
        return self.scene.required_state_keys()

    def record(self, direction: str, msg_type: str,
               payload: dict[str, Any]) -> None:
        self._seq += 1
        self.log.append({"seq": self._seq, "dir": direction,
                         "ts": _now_iso(), "type": msg_type,
                         "payload": payload})

    def devices_on(self) -> set[str]:
        on: set[str] = set()
        for ident in self.scene.devices:
            if self.values.get(f"{ident}.on") == "on":
                on.add(ident)
        return on

    def state_message(self) -> dict[str, Any]:
        return {
            "type": "state",
            "ts": _now_iso(),
            "req_id": None,
            "values": dict(self.values),
            "people_present": list(self.people_present),
            "stock": self.ledger.snapshot(),
        }

    def apply_state(self, values: dict[str, Any],
                    people_present: list[str] | None = None,
                    people_add: list[str] | None = None,
                    people_remove: list[str] | None = None) -> dict[str, Any]:
        self.values.update(values)
        if people_present is not None:
            self.people_present = list(people_present)
        if people_remove:
            gone = set(people_remove)
            self.people_present = [c for c in self.people_present if c not in gone]
        for card in people_add or []:
            if card not in self.people_present:
                self.people_present.append(card)
        if people_present is not None or people_add is not None or people_remove:
            self.values["people.present"] = list(self.people_present)
        missing = [k for k in self.required_state_keys() if k not in self.values]
        if missing:
            raise ValueError(f"缺状态项：{missing}")
        msg = self.state_message()
        self.record("in", "state", msg)
        return msg

    def handle_request(self, card: str, target: str,
                       utterance: str) -> dict[str, Any]:
        req_id = f"r-{self._seq + 1:04d}"
        request = {
            "type": "request",
            "ts": _now_iso(),
            "req_id": req_id,
            "identity": {"card": card},
            "target": {"id": target},
            "utterance": utterance,
        }
        self.record("in", "request", request)

        result = decide(self.scene, self.ledger, card=card, target=target,
                        utterance=utterance, devices_on=self.devices_on())
        if isinstance(result, Clarify):
            decision = {
                "type": "decision", "ts": _now_iso(), "req_id": req_id,
                "verdict": VERDICT_CLARIFY, "rule": None,
                "reasons": [result.question], "physical": False,
                "facts_hash": None,
            }
            self.record("out", "decision", decision)
            return {"decision": decision, "command": None}

        assert isinstance(result, Outcome)
        facts = {k: v.value for k, v in result.facts.items()}
        decision = {
            "type": "decision", "ts": _now_iso(), "req_id": req_id,
            "verdict": result.verdict.value, "rule": result.rule,
            "reasons": list(result.reasons), "physical": result.opens,
            "facts_hash": result.facts_hash,
        }
        self.record("out", "decision", decision)

        command: dict[str, Any] | None = None
        if result.opens:
            obj_id, state_key = self.command_target(
                str(facts.get("intent.target")))
            if obj_id is not None:
                command = {
                    "type": "command", "ts": _now_iso(), "req_id": req_id,
                    "target": obj_id, "state_key": state_key,
                    "open": True, "ttl_s": 5,
                }
                self.record("out", "command", command)

        self.executor.run(result, card=card)
        return {"decision": decision, "command": command}

    def command_target(self, target: str) -> tuple[str | None, str | None]:
        """终端该动哪个物件。从场景数据推，不硬编码物件名。"""
        kind = self.scene.kind_of(target)
        if kind is ObjectKind.DEVICE:
            wanted = target
        elif kind is ObjectKind.CONSUMABLE:
            wanted = "consumable_store"
        elif kind is ObjectKind.SPACE:
            wanted = "actuator_target"
        else:
            return None, None
        for obj in self.scene.view.get("objects", []):
            if obj.get("id") == wanted or obj.get("kind") == wanted:
                key = obj.get("state_key")
                return str(obj["id"]), (str(key) if key else None)
        return None, None

    def scene_payload(self) -> dict[str, Any]:
        return {
            "view": self.scene.view,
            "people": [
                {"card": p.card, "name": p.name, "role": p.role,
                 "quals": sorted(p.quals)}
                for p in self.scene.people.values()
            ],
            "actions": {k: v.get("label") for k, v in
                        self.scene.actions.items()},
            "state": self.state_message(),
        }


def build_terminal(scene: Scene) -> Terminal:
    return Terminal(scene)


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)
