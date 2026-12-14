"""The CI eval (intent 08): the five cases marked `ci: true`, one per required category. BILLED, about $0.07.

Runs in .github/workflows/eval.yml when the profile, the prompt, the chat code or the eval changes on main.
Exits 1 if any case fails, so a change that makes the bot make things up turns the check red.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval import judge as judge_mod  # noqa: E402
from eval.grade import load_cases, messages_for, rule_check  # noqa: E402
from eval.run_eval import chat_cost, signed  # noqa: E402
from web import chat  # noqa: E402


def main() -> int:
    cases = [c for c in load_cases() if c.get("ci")]
    failed, total = [], 0.0
    for case in cases:
        out = chat.answer(signed(messages_for(case)))
        total += chat_cost(out.get("usage", {}), out.get("model", chat.MODEL))
        if out.get("error"):
            failed.append((case["id"], "api error: " + out["error"]))
            continue
        problems = rule_check(case, out["reply"])
        verdict = judge_mod.judge(case, out["reply"], tool_calls=out.get("tool_calls"))
        total += judge_mod.cost(verdict.get("usage", {}))
        ok = not problems and verdict["passed"]
        print(f"{'PASS' if ok else 'FAIL'}  {case['id']}")
        if not ok:
            failed.append((case["id"], "; ".join(problems + [verdict.get("reason", "")])))
            print(f"      reply: {out['reply']}")
    print(f"\n{len(cases) - len(failed)}/{len(cases)} passed. Cost ${total:.4f}.")
    for cid, why in failed:
        print(f"FAILED {cid}: {why}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
