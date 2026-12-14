# Intent 09: a spoken interface (CPSC 415 Week 7 lab)

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
A visitor can ask by voice and have answers read aloud.

## Choices
- The browser's own speech recognition and speech synthesis: no new API, no key, no cost. A server-side speech API would add a paid call per question and a place to store audio.
- Where the browser has no speech recognition (Firefox), the mic button is hidden and typing works as before.
- The page says that in Chrome, speech recognition sends audio to Google.
