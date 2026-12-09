from __future__ import annotations

from engine.load import Scene


class Ledger:
    def __init__(self, scene: Scene, stock: dict[str, int] | None = None):
        self._scene = scene
        self._stock: dict[str, int] = dict(stock) if stock else {
            ident: int(item["initial_stock"])
            for ident, item in scene.consumables.items()
        }

    def stock_of(self, ident: str) -> int:
        return self._stock.get(ident, 0)

    def enough(self, ident: str, need: int = 1) -> bool:
        return self.stock_of(ident) >= need

    def withdraw(self, ident: str, amount: int = 1) -> int:
        if not self.enough(ident, amount):
            raise ValueError(f"余量不足：{ident}")
        self._stock[ident] = self.stock_of(ident) - amount
        return self._stock[ident]

    def snapshot(self) -> dict[str, int]:
        return dict(self._stock)
