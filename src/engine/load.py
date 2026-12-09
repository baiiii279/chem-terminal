from __future__ import annotations

import json
from dataclasses import dataclass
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


def _read(path: Path) -> dict[str, Any]:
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
    )
