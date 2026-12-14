# CLAUDE.md

Abdel-Rhamane's portfolio: a FastAPI site whose chatbot answers "should we work together?" using only `profile/profile.yaml`, plus two lab projects (Fair Split, Mix Finder). Read `spec.md` before changing behavior; the intent for each feature is in `intent/`.

## The rule that matters most
**The profile is the source, the code enforces the limits, the model only words the answer.**
- Never add a fact about Abdel-Rhamane anywhere but `profile/profile.yaml`, and never add one he hasn't confirmed. Suggestions go in a `# REVIEW` comment, which the model never sees.
- Never weaken a grounding rule in `web/prompt.py` to make an eval case pass. Fix the profile or record the failure in `eval/results.md`.
- Never edit `eval/questions.yaml` patterns to turn a real failure into a pass. A pattern that is genuinely wrong may be fixed, with the reason in `eval/results.md`.
- Never mark a project `shipped` before it is deployed or released.
- Every amount the chatbot states comes from the `fair_split` tool result, never from the model.
- Coursework topics are "covered", never skills; only `skills` says what he can do.
- Never put a private detail (email, phone, address, age, grades, salary) in the profile.

## Commands
```bash
source .venv/bin/activate
python -m pytest -q          # no-key tests; must pass before any commit
ruff check .                 # must be clean
uvicorn web.app:app --reload # http://127.0.0.1:8000 (chat needs ANTHROPIC_API_KEY)
python eval/calibrate.py                  # judge calibration estimate (at most about $1.40)
python eval/run_eval.py --runs 1          # eval estimate (at most about $1.20 a run)
python eval/run_eval.py --runs 1 --yes    # BILLED
python eval/ci_eval.py                    # BILLED, about $0.07: the five CI cases (also runs in .github/workflows/eval.yml)
railway up --detach                       # deploy (project personal-site, service web); start command lives in railpack.json
```
Live site: https://web-production-31eadd91.up.railway.app. Secrets are Railway variables (`ANTHROPIC_API_KEY`, `CHAT_SIGNING_KEY`); never print them.

## Conventions
- Money is exact: `Fraction`/`Decimal`, rounded once, at the end (`labs/fairsplit.py`).
- Endpoints return problems as results (`{"ok": false, "error": ...}` or a 4xx with `error`), never a stack trace.
- The page inserts all data with `textContent`, never `innerHTML`.
- No test may call the real API: `tests/conftest.py` removes the key, and the app's `app.state.answer` is swapped for a fake.
- Any choice the intents didn't make goes in spec.md §9 "Decisions". A new dependency goes in `requirements.txt` and spec.md §10.
- Line length 150.

## Never
- Commit `ANTHROPIC_API_KEY` or `.env`. The key lives in the environment and in Railway's variables.
- Run the billed eval without saying what it will cost.

## Where things are recorded
- Costs: the ledger in `README.md`.
- Eval results and verdicts: `eval/results.md`; raw runs in `eval/results/`.
- Agent mistakes and their fixes: `ANNOTATION.md`, only real ones.
- Review rules for pull requests: `REVIEW.md`.
