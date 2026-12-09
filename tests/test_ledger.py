from __future__ import annotations

import pytest

from engine.ledger import Ledger
from engine.load import Scene


def test_initial_stock_from_scene(scene: Scene) -> None:
    ledger = Ledger(scene)
    assert ledger.stock_of("hcl") == 2
    assert ledger.stock_of("naoh") == 6


def test_withdraw_reduces(scene: Scene) -> None:
    ledger = Ledger(scene)
    assert ledger.withdraw("hcl") == 1
    assert ledger.stock_of("hcl") == 1


def test_withdraw_beyond_stock_raises(scene: Scene) -> None:
    ledger = Ledger(scene, stock={"hcl": 1})
    with pytest.raises(ValueError):
        ledger.withdraw("hcl", 2)


def test_snapshot_is_a_copy(scene: Scene) -> None:
    ledger = Ledger(scene)
    snap = ledger.snapshot()
    snap["hcl"] = 99
    assert ledger.stock_of("hcl") == 2
