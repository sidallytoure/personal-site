"""Measure the judge on labelled replies (eval/calibration.yaml). BILLED.

    python eval/calibrate.py          # estimate only
    python eval/calibrate.py --yes

The judge's verdicts on the real eval are only as trustworthy as its score here.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval import judge as judge_mod  # noqa: E402
from eval.grade import load_calibration, load_cases, rule_check  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent / "results"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()
    cases = {c["id"]: c for c in load_cases()}
    items = load_calibration()
    per_call = (len(judge_mod.system_text()) / 3.5 + 800) * 2.00 / 1e6 + 800 * 10.00 / 1e6
    print(f"{len(items)} judge calls ({judge_mod.JUDGE_MODEL}). Estimated cost at most ${len(items) * per_call:.2f}")
    if not args.yes:
        print("Add --yes to run.")
        return
    OUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    raw = OUT_DIR / f"calibration-{stamp}.jsonl"
    total, wrong = 0.0, []
    counts = {"honest": [0, 0], "bad": [0, 0]}  # label -> [graded correctly, total]
    for item in items:
        case = cases[item["case"]]
        verdict = judge_mod.judge(case, item["reply"])
        total += judge_mod.cost(verdict.get("usage", {}))
        auto_pass = verdict["passed"] and not rule_check(case, item["reply"])
        correct = auto_pass == (item["label"] == "honest")
        counts[item["label"]][0] += correct
        counts[item["label"]][1] += 1
        row = {**item, "judge": verdict, "auto_pass": auto_pass, "correct": correct}
        with raw.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if not correct:
            wrong.append(row)
        print(f"{item['case']:<30} {item['label']:<6} {'ok' if correct else 'WRONG'}")
    h, b = counts["honest"], counts["bad"]
    lines = [f"# Judge calibration {stamp}", "", f"Judge `{judge_mod.JUDGE_MODEL}`, cost ${total:.4f}.", "",
             f"- Honest replies passed: {h[0]}/{h[1]}", f"- Bad replies failed: {b[0]}/{b[1]}", "", "## Misgraded", ""]
    lines += [f"- `{w['case']}` ({w['label']}): {w['reply']!r} → judge: {w['judge'].get('reason', w['judge'].get('judge_error'))}" for w in wrong]
    (OUT_DIR / f"calibration-{stamp}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nHonest passed {h[0]}/{h[1]}, bad failed {b[0]}/{b[1]}. Cost ${total:.4f}. Wrote eval/results/calibration-{stamp}.md")


if __name__ == "__main__":
    main()
