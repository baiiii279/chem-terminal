from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from engine.core import ObjectKind, Person


@dataclass(frozen=True)
class Scene:
    people: dict[str, Person]
    consumables: dict[str, dict[str, Any]]
    devices: dict[str, dict[str, Any]]
    spaces: dict[str, dict[str, Any]]
    actions: dict[str, dict[str, Any]]
    lexicon: dict[str, Any]
    rules: list[dict[str, Any]]
    state_items: list[dict[str, Any]] = field(default_factory=list)
    view: dict[str, Any] = field(default_factory=dict)

    def kind_of(self, ident: str) -> ObjectKind | None:
        if ident in self.consumables:
            return ObjectKind.CONSUMABLE
        if ident in self.devices:
            return ObjectKind.DEVICE
        if ident in self.spaces:
            return ObjectKind.SPACE
        return None

    def asset(self, ident: str) -> dict[str, Any] | None:
        for table in (self.consumables, self.devices, self.spaces):
            if ident in table:
                return table[ident]
        return None

    def scene_state_items(self) -> list[dict[str, Any]]:
        """场景自己改的那些。时间与余量归终端，不由场景推。"""
        owned = {"person", "card_swipe", "actuator"}
        return [dict(e) for e in self.state_items
                if str(e.get("changed_by")) in owned]

    def required_state_keys(self) -> list[str]:
        return [str(e["id"]) for e in self.scene_state_items()
                if e.get("used_by_judge")]


def _read(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def load_scene(root: Path) -> Scene:
    people_raw: dict[str, Any] = _read(root / "people.json")["cards"]
    assets = _read(root / "assets.json")
    actions: dict[str, Any] = _read(root / "actions.json")["actions"]
    lexicon = _read(root / "lexicon.json")
    rules: list[dict[str, Any]] = sorted(
        _read(root / "rules.json")["rules"],
        key=lambda r: int(r["priority"]),
    )
    state_doc = _read(root / "state.json")
    state_items: list[dict[str, Any]] = list(state_doc.get("state", []))
    view = _read(root / "view.json")
    people = {
        card: Person(card=card, name=str(p["name"]), role=str(p["role"]),
                     quals=frozenset(str(q) for q in p["quals"]))
        for card, p in people_raw.items()
    }
    return Scene(
        people=people,
        consumables=assets["consumables"],
        devices=assets["devices"],
        spaces=assets["spaces"],
        actions=actions,
        lexicon=lexicon,
        rules=rules,
        state_items=state_items,
        view=view,
    )
