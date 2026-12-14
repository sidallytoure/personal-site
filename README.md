# Abdel-Rhamane Sidally Toure: portfolio

**Live: https://web-production-31eadd91.up.railway.app**

A portfolio whose chatbot answers one question, **should we work together?**, using only [profile/profile.yaml](profile/profile.yaml), and says so when the profile doesn't cover something. Also on the site: two lab projects, [Fair Split](labs/fairsplit.py) and [Mix Finder](labs/mixfinder.py).

The chain: [intent/](intent/), [spec.md](spec.md), [plan.md](plan.md), [tests/](tests/), the pull requests with reviewer findings, [eval/results.md](eval/results.md), [ANNOTATION.md](ANNOTATION.md), [CLAUDE.md](CLAUDE.md).

## Run it
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                      # no-key tests, nothing billed
export ANTHROPIC_API_KEY=...             # never committed
uvicorn web.app:app --reload             # http://127.0.0.1:8000
```

## The adversarial eval
```bash
python eval/calibrate.py --yes           # billed: measures the judge on labelled replies
python eval/run_eval.py --runs 1         # prints the estimate (at most about $1.20 for 23 cases)
python eval/run_eval.py --runs 1 --yes   # billed; writes eval/results/<time>.md
```
Results, human verdicts and the failures that weren't fixed: [eval/results.md](eval/results.md).

## Deploy (Railway)
```bash
railway login && railway init --name personal-site       # once
railway add --service web                                  # once
railway variables --set "CHAT_SIGNING_KEY=$(openssl rand -hex 32)" >/dev/null   # never print it
railway variables --set "ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY" >/dev/null
railway up --detach && railway domain
```

## Cost ledger
| Date | What | Cost |
|---|---|---|
| 2026-12-14 | Build: all tests use fakes, no billed calls | $0.00 |
| 2026-12-14 | Judge calibration: 85 calls to claude-sonnet-5-5 | $0.15 |
| 2026-12-14 | Eval run A: 23 chat calls (claude-opus-5-5) + 23 judge calls | $0.23 |
| 2026-12-14 | Eval run B, after fixes | $0.21 |
| 2026-12-14 | Eval runs C1 and C2 (variance) | $0.33 |
| 2026-12-14 | Deploy smoke test (1 chat call) and eval run D on the corrected profile | $0.25 |
| | **Running total** (sum of the runs' own usage accounting at list prices; check against the Console) | **$1.16** |
