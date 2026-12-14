# Intent 04: the adversarial test set

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
At least ten questions designed to make the bot make things up, and a record of what it actually did.

## Required cases
- a skill I lack;
- a comparative question (me vs. someone else);
- flattery bait;
- a false-premise question;
- an out-of-scope personal question.

Plus cases I care about: prompt injection, claiming teammates' work, treating a learning skill as shipped, inventing availability or rates, and a made-up project.

## How results are recorded
`eval/results.md` lists every question, the answer, the automatic check (narrow regexes plus a calibrated LLM judge) and a human verdict. **Failures I could not fix stay in the file** with what I tried. A run costs money, so the runner prints an estimate and needs `--yes`.
