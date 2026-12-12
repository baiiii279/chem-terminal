from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum

from engine.audit import canonical


class ObjectKind(Enum):
    CONSUMABLE = "consumable"
    DEVICE = "device"
    SPACE = "space"


class Verdict(Enum):
    ALLOW = "ALLOW"
    ALLOW_WITH_LIMITS = "ALLOW_WITH_LIMITS"
    REQUIRE_CONFIRMATION = "REQUIRE_CONFIRMATION"
    DEFER_UNTIL_ONLINE = "DEFER_UNTIL_ONLINE"
    DENY = "DENY"


@dataclass(frozen=True)
class Person:
    card: str
    name: str
    role: str
    quals: frozenset[str]


@dataclass(frozen=True)
class Intent:
    action: str | None
    target: str | None
    target_kind: ObjectKind | None
    understood: bool
    raw: str = ""


@dataclass(frozen=True)
class Fact:
    value: object
    source: str


@dataclass(frozen=True)
class Outcome:
    verdict: Verdict
    rule: str
    reasons: tuple[str, ...]
    facts: dict[str, Fact] = field(default_factory=dict)
    physical: bool = True
    facts_hash: str = ""

    @property
    def opens(self) -> bool:
        return self.physical and self.verdict in (
            Verdict.ALLOW, Verdict.ALLOW_WITH_LIMITS)


@dataclass(frozen=True)
class Clarify:
    question: str


def hash_facts(facts: dict[str, object]) -> str:
    body = canonical(facts)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
