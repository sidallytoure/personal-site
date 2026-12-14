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
python eval/run_eval.py --runs 1         # prints the estimate (at most about $1.44 for 26 cases)
python eval/run_eval.py --runs 1 --yes   # billed; writes eval/results/<time>.md
```
Results, human verdicts and the failures that weren't fixed: [eval/results.md](eval/results.md).

Five of the cases (`ci: true`) also run in GitHub Actions ([.github/workflows/eval.yml](.github/workflows/eval.yml)) when the profile, prompt, chat code or eval changes, about $0.07 a run. They need the `ANTHROPIC_API_KEY` repository secret and are skipped without it. Locally: `python eval/ci_eval.py`.

## From the course (CPSC 415)
- **Tool use (Week 8 lab):** the chatbot can call Fair Split, e.g. "split a $10 pizza between Ana, Ben and Cy". Amounts come only from the tool ([intent 07](intent/07-chatbot-tool.md)).
- **Voice (Week 7 lab):** a mic button and "read answers aloud", using the browser's own speech APIs ([intent 09](intent/09-voice.md)).
- **Eval in CI (Week 11):** above ([intent 08](intent/08-ci-eval.md)).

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
| 2026-12-14 | Judge calibration (98 replies), eval run E (26 cases), calibration again after relabelling | $0.61 |
| 2026-12-14 | Live tool check after deploy (1 chat call) | $0.02 |
| 2026-12-14 | Background update: eval run F (29 cases) and calibration (114 replies) | $0.52 |
| | **Running total** (sum of the runs' own usage accounting at list prices; check against the Console) | **$2.31** |
