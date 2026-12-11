from __future__ import annotations

from engine.load import Scene


def _longest_hit(text: str, table: dict[str, list[str]]) -> str | None:
    best_key: str | None = None
    best_len = 0
    for key, words in table.items():
        for w in words:
            if w in text and len(w) > best_len:
                best_key, best_len = key, len(w)
    return best_key


def read_action(text: str, scene: Scene) -> str | None:
    """只解析动作，不解析对象。对象由调用方给，与话里说什么无关。"""
    return _longest_hit(text, scene.lexicon["actions"])
