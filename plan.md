# Plan

Each step ends with green `pytest` and clean `ruff`, then a pull request reviewed by a separate reviewing agent with `REVIEW.md`.

| # | Step | Intent | Done when |
|---|---|---|---|
| 1 | Chain: intents, spec, plan, CLAUDE.md, REVIEW.md, config | all | committed on `main` |
| 2 | Profile + schema checks | 01 | `test_profile.py` green; owner has reviewed every `# REVIEW` |
| 3 | Grounding prompt | 02 | `test_prompt.py` green |
| 4 | Chat endpoint, limits, page | 03 | `test_chat.py` green; page renders the profile |
| 5 | Fair Split, Mix Finder | 05, 06 | `test_labs.py` green |
| 6 | Adversarial set, grader, runner | 04 | `test_eval_set.py` green |
| 7 | Billed eval run, results recorded, fixes | 04 | `eval/results.md` has every case with a verdict; unfixed failures explained |
| 8 | Deploy to Railway | 03 | the public URL answers a question |
| 9 | ANNOTATION.md, README cost ledger, CLAUDE.md current | all | reviewed in the last PR |

| 10 | Syllabus labs: chatbot tool, CI eval, voice; coursework section | 07, 08, 09 | `test_tools.py`, CI subset tests green; eval run recorded; redeployed |

Pull requests: PR 1 = steps 2–4, PR 2 = step 5, PR 3 = steps 6–7, PR 4 = steps 8–9, PR 5 = the repo link, PR 6 = step 10.
