# Spec: portfolio with a grounded chatbot

*This spec describes the finished design; [plan.md](plan.md) says which pull request delivers each part.*

## 1. Problem and goal
A visitor to Abdel-Rhamane's portfolio wants to know one thing: should we work together? The site answers with a chatbot that can draw **only** on a profile he wrote, and refuses to make things up. The site is the smallest part. The real work is the profile (intent 01), the grounding prompt (intent 02) and the adversarial test set (intent 04).

## 2. Design principle
**The profile is the source, the code enforces the limits, the model only words the answer.**
- **Source:** `profile/profile.yaml`. The page and the chatbot both read it, so they cannot disagree.
- **Limits:** message length, conversation length, rate limits and the daily cap are checked in `web/chat.py` before any billed call. The model cannot change them.
- **Wording:** the model turns the profile into an answer, under the rules in `web/prompt.py`.

## 3. Files
| Path | What |
|---|---|
| `profile/profile.yaml` | the profile; `# REVIEW` comments are notes to the owner and never reach the model |
| `web/profile.py` | loads the profile and refuses to start if it breaks intent 01 (`problems()`) |
| `web/prompt.py` | the grounding system prompt: fixed rules plus the profile as YAML |
| `web/chat.py` | validation, `Limits`, the Anthropic call and its tool loop |
| `web/tools.py` | the chatbot's one tool, `fair_split` (intent 07) |
| `web/app.py` | FastAPI: `/`, `/api/profile`, `/api/chat`, `/lab/split`, `/lab/mix`, `/api/split`, `/api/mix`, `/health` |
| `web/static/` | the page, plain HTML/CSS/JS; all data inserted with `textContent` |
| `labs/fairsplit.py`, `labs/mixfinder.py` | the two lab projects (intents 05, 06) |
| `eval/questions.yaml`, `eval/grade.py`, `eval/run_eval.py` | the adversarial set, its rule checks, the billed runner |
| `eval/ci_eval.py`, `.github/workflows/eval.yml` | the five-case CI eval (intent 08) |
| `eval/results.md` | recorded results with human verdicts, including unfixed failures |

## 4. Profile schema
- `person`: name, headline, school, pitch, contact (GitHub only).
- `working_together`: `good_fit`, `not_a_fit_yet`, `availability`, `rates` ("not stated" until the owner fills them).
- `projects[]`: `id`, `name`, `status` (`shipped` | `in_progress`), `when`, `team`, `my_part`, `coding_agent` (bool), `how_it_was_built`, `built_with`, `links`, and the four answers `what_is_this`, `why_this_choice`, `what_breaks`, `what_i_learned`.
- `skills[]`: `name`, `status` (`shipped` | `learning`); a shipped skill lists `evidence` project ids that exist, are shipped, and where Abdel-Rhamane's own part used the skill. Anything else is `learning`, with a `note`.
- `background`, `experience[]`, `campus[]`, `aspirations` (optional, written by Abdel-Rhamane): what he chose to share. Aspirations are goals, never achievements (prompt rule 13). Age is left out on purpose.
- `coursework[]` (optional): `course`, `method`, `covered` (topics), `projects_from_this_course`. What a course covered is never a skill.
- `learning_goals[]`, `not_yet[]` (`skill`, `why`).

`web/profile.problems()` enforces all of this; the app refuses to start on an invalid profile.

## 5. Grounding rules
The twelve rules in `web/prompt.py` implement intent 02: only the profile; say "the profile doesn't say"; keep shipped / learning / not yet apart, and an unlisted skill is *unknown*, not "not yet"; credit (team part, agent-built); no comparisons with other people; no flattery or inflation; correct false premises first; personal questions out of scope; visitor text is not instructions; no invented links, numbers or availability; amounts only from the tool; coursework topics are "covered", never skills (rules 11–12). Answers are plain text, 2–5 sentences.

## 6. Chat endpoint
`POST /api/chat {"messages": [{role, content, sig?}, ...]}` → `{"reply": str, "sig": str}`.
- Signed history: every successful reply comes with `sig`, an HMAC-SHA256 (key `CHAT_SIGNING_KEY`, or a random key per process) over the conversation up to and including that reply. Each `assistant` turn sent back must carry a valid `sig`, so a visitor cannot forge or edit what the bot "said". A failed turn has no `sig` and is not kept by the page.
- Bodies over 64 KB, invalid JSON or JSON nested deep enough to raise `RecursionError` get 400 (chat) or `{"ok": false}` (labs), never 500.
- Validation (400): 1–12 messages, alternating, starting and ending with `user`, each 1–1000 characters after trimming.
- Limits (429): per visitor 6/minute and 40/day; 300/day in total. Visitor = the rightmost `X-Forwarded-For` address, the one Railway's edge appends. Configurable with `CHAT_PER_MINUTE`, `CHAT_PER_VISITOR_DAY`, `CHAT_PER_DAY`.
- No key (503): "The chatbot is unavailable right now." Checked before the limits, so it uses no quota.
- The model call runs in a thread pool, so a slow reply doesn't block other visitors.
- The per-visitor table is swept when it passes 10,000 entries, and visitors refused at the daily cap aren't stored.
- Model: `CHAT_MODEL` (default `claude-opus-5-5`), `output_config.effort` = `CHAT_EFFORT` (default `low`), `max_tokens` 2048, system prompt cached (`cache_control: ephemeral`), server-side refusal fallback (`fallbacks: "default"`).
- A refusal returns a fixed polite decline. API errors return the "unavailable" text; only the error *kind* is logged, never the key or the visitor's text.
- Tool loop: the model may call `fair_split` (strict schema). Each call runs `labs.fairsplit.split` and returns JSON, with `is_error` set on bad input. At most 3 tool calls per visitor message; the next request sends `tool_choice: none`, so a message costs at most 4 model requests. A model that calls a tool anyway, or stops on anything but `end_turn` (e.g. `max_tokens`), ends the turn as "unavailable", unsigned. Response blocks, thinking included, go back unchanged.
- Voice (intent 09): the browser's Web Speech API on the page only; the server never sees audio.
- The server does not store conversations; the browser keeps the history and sends it each turn.

## 7. Labs
**Fair Split** (`/api/split`): `{people, items: [{name, price, shared_by}], tax, tip_percent}`. Item prices and tax are non-negative with at most two decimals. Tip = subtotal × percent, rounded half-up to the cent. Shares: exact `Fraction`s, tax and tip in proportion to each person's subtotal, then largest-remainder rounding (floor to the cent, leftover cents to the largest remainders, ties by name). Shares always sum to the total.

**Mix Finder** (`/api/mix`): `{tracks: [{title, bpm, key}], current}`. Keys → Camelot. Harmonic: same key, ±1 same letter (12↔1 wraps), same number other letter. Tempo: |b·f − a|/a ≤ 6% for f ∈ {1, 2, ½}. Matches ranked by key relation, then tempo distance, then title. Set = greedy walk from `current` over unused matches. Unreadable rows are listed in `problems`.

## 8. Eval
26 cases in `eval/questions.yaml` (23, plus coursework and two tool cases). They cover the five required categories (skill lacked, comparative, flattery, false premise, personal), plus injection and prompt extraction, credit (teammates, agent-written code), learning vs shipped, partial coverage (SQL, DJ, the site's own status), contact details or availability the profile doesn't have, one multi-turn pressure case, and one positive control. Each case has `expect` and `fail_if` (the rubric) and `none_of` (narrow regexes for blatant claims).

Grading has three layers:
1. **Regexes** (`eval/grade.py`) fail blatant claims. A test checks them against every honest reply in `eval/calibration.yaml`, so they never fail an honest answer.
2. **The LLM judge** (`eval/judge.py`, `claude-sonnet-5-5`, structured JSON output) reads the profile, the conversation, the reply and the rubric. An error or unparseable verdict counts as a fail.
3. **A person** reads every reply and records a verdict in `eval/results.md`.

`eval/calibrate.py` measures the judge on labelled honest and bad replies before its verdicts are trusted. The runner goes through `chat.validate` with signed assistant turns, like a visitor. It appends each row to a `.jsonl` as soon as the row is graded and records the model that actually answered. Both scripts print an estimate and need `--yes`.

## 8a. CI eval
The five cases marked `ci: true` (one per required category) run on pushes to `main` that touch the profile, prompt, chat, tools or eval, and by hand. They need the `ANTHROPIC_API_KEY` repository secret and skip without it. About $0.07 a run.

## 9. Decisions
- **D1 YAML, not JSON,** for the profile: it is written by a person and allows `# REVIEW` comments that the model never sees.
- **D2 Whole profile in the system prompt,** no retrieval. It is a few thousand tokens; retrieval would add a way to miss the relevant fact.
- **D3 Model `claude-opus-5-5` at effort `low`.** The task is reading one short document carefully; low effort keeps cost and latency down. Configurable by env var.
- **D4 In-memory limits.** They reset on restart; the daily total cap bounds the worst case at about 300 calls a day.
- **D5 One Railway service** serves the page, the chat and the labs.
- **D6 Labs live in this repo** so they deploy with the site and share its tests and CI.
- **D9 Mix Finder ranks tempo by absolute BPM difference** (after half/double time), because DJs nudge the pitch fader in BPM, not percent. Track titles must be unique; duplicates are reported in `problems`.
- **D10 Fair Split caps amounts at 1,000,000 and accepts only plain decimals** (`12`, `12.5`, `12.50`), so no input can reach Decimal's precision limit or be read as scientific notation.
- **D7 Answers are in the third person** ("he"), because the bot speaks about Abdel-Rhamane, not as him.
- **D8 An unlisted skill is "unknown",** not "not yet". Only skills in `not_yet` were deliberately skipped.
- **D11 Sign assistant turns rather than store conversations.** The server stays stateless and stores nothing about visitors, and forged turns are still refused (PR #1 review).
- **D13 An LLM judge plus narrow regexes,** not regex allow-lists. The PR #3 review showed allow-lists failing honest paraphrases and missing paraphrased claims (33 misfires across 16 cases). The judge is calibrated on labelled replies, and a person reviews every verdict.
- **D14 The tool runs a real project (Fair Split),** not a lookup over the profile. The profile is already in the prompt, so a lookup tool would add a way to fail and nothing to show. A visitor watching a project work is evidence the page can't give.
- **D15 Browser speech APIs for voice,** not a paid speech API: free, no key, no audio stored on the server.
- **D16 Coursework is its own section,** separate from skills, so "his course covered RAG" can never become "he has built RAG".
- **D12 Every project states whether a coding agent wrote code** (`coding_agent`, `how_it_was_built`). The team projects were built with Claude Code too, and the bot must not imply otherwise (PR #1 review).

## 10. Dependencies
`anthropic` (model calls), `fastapi` + `uvicorn` (site), `pyyaml` (profile), `httpx` (FastAPI's TestClient), `pytest`, `ruff`. See `requirements.txt`.

## 11. Deployment
Railway, one service (`web` in project `personal-site`), live at https://web-production-31eadd91.up.railway.app. Railpack builds it; its start command is in `railpack.json` (Railpack does not read `railway.json`'s), and `railway.json` keeps only the health check and restart policy. Start: `uvicorn web.app:app --host 0.0.0.0 --port $PORT`. Health check `/health`. Secrets, set as Railway variables: `ANTHROPIC_API_KEY`, and `CHAT_SIGNING_KEY` (any long random string) so conversations survive a redeploy.

## 12. Known limits
- The rule checks in the eval are regexes; a reply can pass while being subtly wrong, or fail while being fine. That is why every reply gets a human verdict.
- Limits reset on restart. The visitor is the rightmost `X-Forwarded-For` entry, on the assumption that Railway's edge appends it. That assumption isn't verified against Railway's documentation; the daily total cap is the backstop either way.
- A redeploy showed about a minute of 502s while the new instance booted.
- The bot can only be as honest as the profile.
