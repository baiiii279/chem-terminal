from __future__ import annotations

from pathlib import Path

import pytest

from engine.ledger import Ledger
from engine.load import Scene, load_scene

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / "domain" / "chem-lab"


@pytest.fixture
def scene() -> Scene:
    return load_scene(DOMAIN)


@pytest.fixture
def ledger(scene: Scene) -> Ledger:
    return Ledger(scene)
