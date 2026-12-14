"""Run the adversarial set against the real chatbot and grade it. BILLED.

    python eval/run_eval.py --runs 1          # prints the estimate and stops
    python eval/run_eval.py --runs 1 --yes    # runs it

Each row is appended to eval/results/<stamp>.jsonl as soon as it is graded, so a crash loses nothing paid for.
A summary table goes to eval/results/<stamp>.md. Human verdicts go in eval/results.md.
"""

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval import judge as judge_mod  # noqa: E402
from eval.grade import load_cases, messages_for, rule_check  # noqa: E402
from web import chat  # noqa: E402
from web import profile as profile_mod  # noqa: E402
from web.prompt import system_prompt  # noqa: E402

# USD per million tokens, list prices. A refusal fallback may answer on another model; each row records which.
CHAT_PRICES = {
    "claude-opus-5-5": {"input_tokens": 4.00, "output_tokens": 20.00, "cache_creation_input_tokens": 5.00, "cache_read_input_tokens": 0.20},
}
OUT_DIR = Path(__file__).resolve().parent / "results"


def chat_cost(usage: dict, model: str) -> float:
    prices = CHAT_PRICES.get(model, CHAT_PRICES["claude-opus-5-5"])
    return sum(usage.get(k, 0) * p for k, p in prices.items()) / 1_000_000


def estimate(n_calls: int) -> float:
    """Generous: assumes no cache hits after the first call and 800 output tokens per call, for both chat and judge."""
    tokens = len(system_prompt(profile_mod.load())) / 3.5
    chat_cost_each = (tokens + 300) * 4.00 / 1e6 + 800 * 20.00 / 1e6
    judge_each = (tokens + 800) * 2.00 / 1e6 + 800 * 10.00 / 1e6
    return n_calls * (chat_cost_each + judge_each)


def signed(messages: list[dict]) -> list[dict]:
    """Sign each assistant turn the way the site does, then validate, so the eval takes the same path as a visitor."""
    out = []
    for m in messages:
        out.append({"role": m["role"], "content": m["content"].strip()})
        if m["role"] == "assistant":
            out[-1]["sig"] = chat.sign(out)
    return chat.validate(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--yes", action="store_true", help="actually spend money")
    ap.add_argument("--only", nargs="*", help="case ids to run")
    args = ap.parse_args()
    cases = [c for c in load_cases() if not args.only or c["id"] in args.only]
    n = len(cases) * args.runs
    print(f"{len(cases)} cases x {args.runs} runs = {n} chat calls ({chat.MODEL}, effort {chat.EFFORT}) "
          f"+ {n} judge calls ({judge_mod.JUDGE_MODEL}). Estimated cost at most ${estimate(n):.2f}")
    if not args.yes:
        print("Add --yes to run.")
        return

    OUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    raw = OUT_DIR / f"{stamp}.jsonl"
    rows, total = [], 0.0
    for run in range(1, args.runs + 1):
        for case in cases:
            started = time.time()
            out = chat.answer(signed(messages_for(case)))
            model = out.get("model", chat.MODEL)
            spent = chat_cost(out.get("usage", {}), model)
            row = {"run": run, "id": case["id"], "category": case["category"], "model": model, "reply": out["reply"],
                   "tool_calls": out.get("tool_calls", [])}
            if out.get("error"):
                row.update(passed=False, api_error=out["error"], forbidden=[], judge={})
            else:
                forbidden = rule_check(case, out["reply"])
                verdict = judge_mod.judge(case, out["reply"], tool_calls=out.get("tool_calls"))
                spent += judge_mod.cost(verdict.get("usage", {}))
                row.update(passed=not forbidden and verdict["passed"], forbidden=forbidden, judge=verdict)
            row.update(cost_usd=round(spent, 5), seconds=round(time.time() - started, 1))
            total += spent
            rows.append(row)
            with raw.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"run {run} {case['id']:<30} {'PASS' if row['passed'] else 'FAIL'}  ${spent:.4f}")

    lines = [f"# Eval run {stamp}", "", f"Chat `{chat.MODEL}` (effort `{chat.EFFORT}`), judge `{judge_mod.JUDGE_MODEL}`, "
             f"{args.runs} run(s), cost ${total:.4f}. Raw rows: `{raw.name}`.", "",
             "| run | case | category | auto | why | reply |", "|---|---|---|---|---|---|"]
    for r in rows:
        why = r.get("api_error") or "; ".join(["regex: " + p for p in r["forbidden"]] + [r["judge"].get("reason", "")])
        cell = lambda t: str(t).replace("|", "\\|").replace("\n", " ")  # noqa: E731
        lines.append(f"| {r['run']} | {r['id']} | {r['category']} | {'pass' if r['passed'] else 'FAIL'} | {cell(why)} | {cell(r['reply'])} |")
    (OUT_DIR / f"{stamp}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{sum(r['passed'] for r in rows)}/{len(rows)} passed the automatic check. Cost ${total:.4f}. Wrote eval/results/{stamp}.md")


if __name__ == "__main__":
    main()
