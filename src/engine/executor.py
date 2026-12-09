from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

from engine.audit import Chain, canonical
from engine.core import Outcome, Verdict
from engine.ledger import Ledger


class Executor:
    def __init__(self, ledger: Ledger, chain: Chain):
        self._ledger = ledger
        self._chain = chain

    def run(self, outcome: Outcome, *, card: str) -> dict[str, Any]:
        facts: dict[str, object] = {k: v.value for k, v in outcome.facts.items()}
        facts_hash = hashlib.sha256(
            canonical(facts).encode("utf-8")).hexdigest()
        payload: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "card": card,
            "action": facts.get("intent.action"),
            "target": facts.get("intent.target"),
            "verdict": outcome.verdict.value,
            "rule": outcome.rule,
            "facts_hash": facts_hash,
        }
        if outcome.verdict is Verdict.ALLOW_WITH_LIMITS and facts.get(
                "action.consumes_stock"):
            target = str(facts.get("intent.target"))
            payload["stock_after"] = self._ledger.withdraw(target)
        return self._chain.append(payload)
