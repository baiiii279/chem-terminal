from __future__ import annotations

from datetime import datetime, time
from typing import Any

from engine.authz import qual_ok
from engine.brain import read_action
from engine.core import Clarify, Fact, Intent, ObjectKind, Outcome, hash_facts
from engine.ledger import Ledger
from engine.load import Scene
from engine.policy import evaluate

CLARIFY_QUESTION = "没听清你要做什么，请说清动作和对象"


def _within(window: str, now: datetime) -> bool:
    start_s, _, end_s = window.partition("-")
    start = time.fromisoformat(start_s)
    end = time.fromisoformat(end_s)
    cur = now.time()
    if start <= end:
        return start <= cur <= end
    return cur >= start or cur <= end


def _device_ok(scene: Scene, spec: dict[str, Any], asset: dict[str, Any],
               devices_on: set[str]) -> bool:
    if spec.get("requires_device_on") != "declared":
        return True
    needed = asset.get("requires_device")
    if needed is None:
        return True
    return str(needed) in devices_on


def _collect(scene: Scene, card: str, intent: Intent, ledger: Ledger,
             devices_on: set[str], now: datetime) -> dict[str, object]:
    person = scene.people.get(card)
    spec = scene.actions.get(intent.action or "")
    asset = scene.asset(intent.target) if intent.target else None
    kind_matches = bool(
        spec and intent.target_kind and
        spec.get("target_kind") == intent.target_kind.value)
    facts: dict[str, object] = {
        "subject.known": person is not None,
        "object.known": asset is not None,
        "intent.action": intent.action,
        "intent.target": intent.target,
        "intent.target_kind": (
            intent.target_kind.value if intent.target_kind else None),
        "intent.kind_matches": kind_matches,
        "action.read_only": bool(spec.get("read_only")) if spec else False,
        "action.consumes_stock": (
            bool(spec.get("consumes_stock")) if spec else False),
        "authz.qual_ok": bool(person and spec and asset and
                              qual_ok(person, spec, asset)),
        "device.state_ok": bool(spec and asset and
                                _device_ok(scene, spec, asset, devices_on)),
        "stock.enough": True,
        "space.open_ok": True,
    }
    if spec and asset and spec.get("consumes_stock") and intent.target:
        facts["stock.enough"] = ledger.enough(intent.target)
    if intent.target_kind is ObjectKind.SPACE and asset is not None:
        facts["space.open_ok"] = _within(
            str(asset.get("open", "00:00-24:00")), now)
    return facts


def decide(scene: Scene, ledger: Ledger, *,
           card: str, target: str, utterance: str,
           devices_on: set[str] | None = None,
           now: datetime | None = None) -> Outcome | Clarify:
    """三样输入各传各的：card 管身份，target 管对象，utterance 管动作意图。

    对象由调用方给，与话里说什么无关。话只用来解析动作。
    """
    action = read_action(utterance, scene)
    if action is None:
        return Clarify(CLARIFY_QUESTION)
    kind = scene.kind_of(target)
    intent = Intent(action=action, target=target, target_kind=kind,
                    understood=True, raw=utterance)
    facts = _collect(scene, card, intent, ledger,
                     devices_on or set(), now or datetime.now())
    rule, verdict = evaluate(scene.rules, facts)
    reason = (str(rule["reason"]),) if rule.get("reason") else ()
    snapshot = {k: Fact(v, "scene") for k, v in facts.items()}
    physical = not bool(facts["action.read_only"])
    return Outcome(verdict=verdict, rule=str(rule["id"]), reasons=reason,
                   facts=snapshot, physical=physical,
                   facts_hash=hash_facts(facts))
