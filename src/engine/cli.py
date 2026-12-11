from __future__ import annotations

import json
from pathlib import Path

from engine.audit import Chain
from engine.core import Clarify, Outcome
from engine.executor import Executor
from engine.ledger import Ledger
from engine.load import load_scene
from engine.pipeline import decide

DOMAIN = Path(__file__).resolve().parents[2] / "domain" / "chem-lab"


def main(argv: list[str] | None = None) -> int:
    cases = json.loads(
        (DOMAIN / "demo.json").read_text(encoding="utf-8"))["cases"]
    scene = load_scene(DOMAIN)
    ledger = Ledger(scene)
    chain = Chain(b"demo-key")
    executor = Executor(ledger, chain)

    for case in cases:
        result = decide(scene, ledger, card=case["card"],
                        target=case["target"], utterance=case["text"],
                        devices_on=set(case.get("devices_on", [])))
        prefix = f"{case['note']:<14} {case['text']:<16}"
        if isinstance(result, Clarify):
            print(f"{prefix} 回问：{result.question}")
            continue
        assert isinstance(result, Outcome)
        executor.run(result, card=case["card"])
        reason = result.reasons[0] if result.reasons else ""
        move = "执行" if result.opens else "不执行"
        print(f"{prefix} {result.verdict.value:<22}{result.rule:<6} {move}  {reason}")

    ok, broken = chain.verify()
    print(f"\n审计链 {len(chain.entries)} 条，校验 "
          f"{'通过' if ok else f'断在 {broken}'}")
    print(f"台账余量：{ledger.snapshot()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
