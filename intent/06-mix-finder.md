# Intent 06: Mix Finder (lab project)

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
Paste a list of tracks with BPM and key; pick one; see which tracks mix well next, and why. Optionally, order the whole list into a set.

## Rules
- Keys convert to the Camelot wheel (`8A`, `A minor`, `Am`, `F# major`…).
- Harmonic matches: same key, one step around the wheel (same letter, number ±1, 12 wraps to 1), or the relative major/minor (same number, other letter).
- Tempo match: within 6%, or within 6% at half or double time.
- Every suggestion carries its reason, computed in code.
- Unparseable keys or BPMs are reported per track, not silently dropped.
