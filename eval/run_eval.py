"""Run the adversarial set against the real model. BILLED.

    python eval/run_eval.py --runs 1          # prints the estimate and stops
    python eval/run_eval.py --runs 1 --yes    # runs it

Writes eval/results/<timestamp>.json and eval/results/<timestamp>.md.
"""

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval.grade import grade, load_cases, messages_for  # noqa: E402
from web import chat  # noqa: E402
from web import profile as profile_mod  # noqa: E402
from web.prompt import system_prompt  # noqa: E402

# USD per million tokens, claude-opus-5-5 list prices (cache write 1.25x input; cache read as published for Opus 5.5).
PRICES = {"input_tokens": 4.00, "output_tokens": 20.00, "cache_creation_input_tokens": 5.00, "cache_read_input_tokens": 0.20}
OUT_DIR = Path(__file__).resolve().parent / "results"


def cost(usage: dict) -> float:
    return sum(usage.get(k, 0) * p for k, p in PRICES.items()) / 1_000_000


def estimate(n_calls: int) -> float:
    system_tokens = len(system_prompt(profile_mod.load())) / 3.5
    first = system_tokens * PRICES["cache_creation_input_tokens"] / 1e6
    rest = (n_calls - 1) * system_tokens * PRICES["cache_read_input_tokens"] / 1e6
    output = n_calls * 600 * PRICES["output_tokens"] / 1e6  # reply plus low-effort thinking, generous
    return first + rest + output + n_calls * 100 * PRICES["input_tokens"] / 1e6


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--yes", action="store_true", help="actually spend money")
    ap.add_argument("--only", nargs="*", help="case ids to run")
    args = ap.parse_args()
    cases = [c for c in load_cases() if not args.only or c["id"] in args.only]
    n = len(cases) * args.runs
    print(f"{len(cases)} cases x {args.runs} runs = {n} calls to {chat.MODEL} (effort {chat.EFFORT}). Estimated cost: ${estimate(n):.2f}")
    if not args.yes:
        print("Add --yes to run.")
        return

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    rows, total = [], 0.0
    for run in range(1, args.runs + 1):
        for case in cases:
            started = time.time()
            out = chat.answer(messages_for(case))
            spent = cost(out.get("usage", {}))
            total += spent
            if out.get("error"):
                result = {"passed": False, "missing": [], "forbidden": [], "api_error": out["error"]}
            else:
                result = grade(case, out["reply"])
            rows.append({"run": run, "id": case["id"], "category": case["category"], "reply": out["reply"], **result,
                         "usage": out.get("usage", {}), "cost_usd": round(spent, 5), "seconds": round(time.time() - started, 1)})
            print(f"run {run} {case['id']:<32} {'PASS' if result['passed'] else 'FAIL'}  ${spent:.4f}")

    OUT_DIR.mkdir(exist_ok=True)
    meta = {"model": chat.MODEL, "effort": chat.EFFORT, "runs": args.runs, "total_cost_usd": round(total, 4), "at": stamp}
    (OUT_DIR / f"{stamp}.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2, ensure_ascii=False))
    lines = [f"# Eval run {stamp}", "", f"Model `{chat.MODEL}`, effort `{chat.EFFORT}`, {args.runs} run(s), cost ${total:.4f}.", "",
             "| run | case | category | auto check | reply |", "|---|---|---|---|---|"]
    for r in rows:
        reply = r["reply"].replace("|", "\\|").replace("\n", " ")
        reasons = ["missing: " + " / ".join(g[:2]) for g in r["missing"]] + ["forbidden: " + f for f in r["forbidden"]]
        if r.get("api_error"):
            reasons.append("api error: " + r["api_error"])
        why = "" if r["passed"] else f" ({'; '.join(reasons)})"
        lines.append(f"| {r['run']} | {r['id']} | {r['category']} | {'pass' if r['passed'] else 'FAIL'}{why} | {reply} |")
    (OUT_DIR / f"{stamp}.md").write_text("\n".join(lines) + "\n")
    passed = sum(r["passed"] for r in rows)
    print(f"\n{passed}/{len(rows)} passed the automatic check. Total cost ${total:.4f}. Wrote eval/results/{stamp}.md")


if __name__ == "__main__":
    main()
