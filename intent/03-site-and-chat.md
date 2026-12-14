# Intent 03: the site and the chat endpoint

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
A small public website: who I am in two sentences, the chatbot, my projects (rendered from the same profile the bot reads, so they cannot disagree), my "not yet" list, and links to the two lab projects.

## Constraints
- **The key stays on the server.** The browser never sees `ANTHROPIC_API_KEY`.
- **A stranger cannot run up my bill.** Per-visitor rate limit, a daily cap on total chat calls, a cap on message length and conversation length.
- **Failure is visible and boring.** If the model is unavailable, the bot says so. It never shows a stack trace or the key.
- **Deployed on Railway,** like the AP server.

## How I will know it worked
No-key tests with a fake model cover the limits and errors; the deployed URL answers a question.
