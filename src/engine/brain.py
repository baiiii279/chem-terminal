from __future__ import annotations

from engine.core import Intent
from engine.load import Scene


def _longest_hit(text: str, table: dict[str, list[str]]) -> str | None:
    best_key: str | None = None
    best_len = 0
    for key, words in table.items():
        for w in words:
            if w in text and len(w) > best_len:
                best_key, best_len = key, len(w)
    return best_key


def read(text: str, scene: Scene) -> Intent:
    action = _longest_hit(text, scene.lexicon["actions"])
    target = _longest_hit(text, scene.lexicon["objects"])
    kind = scene.kind_of(target) if target else None
    understood = action is not None and target is not None
    return Intent(action=action, target=target, target_kind=kind,
                  understood=understood, raw=text)
