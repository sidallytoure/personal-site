# REVIEW.md: how a pull request is reviewed

Every pull request gets a review pass from a **separate reviewing agent** that did not write the change. Give it this file, the diff and `spec.md`. Abdel-Rhamane reads the review, decides on each finding, and the decision is recorded in the pull request.

## The reviewer's instructions
You are reviewing a portfolio site whose chatbot must never make things up about its owner. For each problem give the file and line, a concrete input and what goes wrong, and a severity:
- **blocker:** the bot could state something not in the profile, a key could leak, or a stranger could run up the bill;
- **major:** behavior differs from spec.md or an intent, or a misuse case is untested;
- **minor:** clarity or style.
Say "no findings" for a section with none.

## Checklist
### 1. Grounding
- [ ] Every new fact about Abdel-Rhamane is in `profile/profile.yaml`, nowhere else (not in the prompt, the page or the code).
- [ ] No grounding rule in `web/prompt.py` was weakened; any change is reflected in intent 02 and spec.md §5.
- [ ] `# REVIEW` notes are YAML comments, not string content.
- [ ] Team projects state `my_part`; agent-built projects say so.

### 2. Cost and abuse
- [ ] Every path to the model goes through `chat.validate` and `Limits.check` first.
- [ ] No test can reach the real API.
- [ ] The key is not logged, returned, or committed.

### 3. Page
- [ ] Data is inserted with `textContent`; no `innerHTML` with profile or model text.

### 4. Labs
- [ ] Fair Split shares still sum to the total for every input in the tests; money is never a float.
- [ ] Mix Finder reasons are computed in code.

### 5. Eval
- [ ] `eval/questions.yaml` still covers the five required categories and has at least ten cases.
- [ ] No pattern was loosened to hide a failure; results changes are explained in `eval/results.md`.

### 6. The chain stays consistent
- [ ] Behavior changes are in spec.md; new choices are in §9; new dependencies in §10 and `requirements.txt`.
- [ ] Billed work is in the README cost ledger.
