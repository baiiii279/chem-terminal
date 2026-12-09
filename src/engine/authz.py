from __future__ import annotations

from typing import Any

from engine.core import Person


def required_qual(spec: dict[str, Any], asset: dict[str, Any]) -> str | None:
    need = spec.get("requires_qual")
    if need is None:
        return None
    if isinstance(need, dict):
        key = str(asset.get("class", ""))
        mapped = need.get(key)
        return str(mapped) if mapped is not None else None
    return str(need)


def qual_ok(person: Person, spec: dict[str, Any],
            asset: dict[str, Any]) -> bool:
    need = required_qual(spec, asset)
    if need is None:
        return True
    return need in person.quals
