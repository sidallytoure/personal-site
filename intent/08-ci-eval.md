# Intent 08: an eval that runs in CI (CPSC 415 Week 11)

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
When the profile, the prompt, the chat code or the eval changes on `main`, five adversarial cases run in GitHub Actions, one per required category, and the check turns red if the bot makes something up.

## Constraints
- Billed, so it runs only on those paths or by hand, never on every push. About $0.07 a run.
- The key is a repository secret. Without it, the workflow skips the eval instead of failing.
- Pull requests from forks never get the secret.
