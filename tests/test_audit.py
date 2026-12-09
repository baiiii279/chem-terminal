from __future__ import annotations

from engine.audit import GENESIS, Chain


def _payload(n: int) -> dict:
    return {"card": f"C{n}", "action": "a", "verdict": "ALLOW", "rule": "R-1"}


def test_empty_chain_verifies() -> None:
    chain = Chain(b"k")
    assert chain.verify() == (True, None)
    assert chain.head == GENESIS


def test_append_and_verify() -> None:
    chain = Chain(b"k")
    for i in range(1, 6):
        chain.append(_payload(i))
    ok, broken = chain.verify()
    assert ok is True
    assert broken is None
    assert [e["seq"] for e in chain.entries] == [1, 2, 3, 4, 5]


def test_tamper_is_located() -> None:
    chain = Chain(b"k")
    for i in range(1, 6):
        chain.append(_payload(i))
    chain.entries[2]["payload"]["verdict"] = "DENY"
    ok, broken = chain.verify()
    assert ok is False
    assert broken == 3


def test_other_key_cannot_verify() -> None:
    chain = Chain(b"k1")
    chain.append(_payload(1))
    forged = Chain(b"k2")
    forged.append(_payload(1))
    assert chain.head != forged.head
