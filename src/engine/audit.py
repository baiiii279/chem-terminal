from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

GENESIS = "genesis"


def canonical(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(key: bytes, prev: str, payload: dict[str, Any]) -> str:
    body = canonical(payload)
    return hmac.new(key, f"{prev}|{body}".encode(), hashlib.sha256).hexdigest()


class Chain:
    def __init__(self, key: bytes):
        self._key = key
        self._head = GENESIS
        self._entries: list[dict[str, Any]] = []

    def append(self, payload: dict[str, Any]) -> dict[str, Any]:
        seal = digest(self._key, self._head, payload)
        record: dict[str, Any] = {"seq": len(self._entries) + 1,
                                  "prev": self._head, "seal": seal,
                                  "payload": payload}
        self._entries.append(record)
        self._head = seal
        return record

    @property
    def head(self) -> str:
        return self._head

    @property
    def entries(self) -> list[dict[str, Any]]:
        return list(self._entries)

    def verify(self) -> tuple[bool, int | None]:
        prev = GENESIS
        for i, record in enumerate(self._entries, start=1):
            if record["seq"] != i or record["prev"] != prev:
                return False, int(record["seq"])
            expect = digest(self._key, prev, record["payload"])
            if expect != record["seal"]:
                return False, int(record["seq"])
            prev = str(record["seal"])
        return True, None
