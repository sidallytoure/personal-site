# Intent 05: Fair Split (lab project)

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval.

## What I want
A bill splitter where the shares add up to the bill **to the cent**, every time. Items can be shared by some people and not others; tax and tip are divided in proportion to what each person ordered.

## Why
The AP agent taught me that money is `Decimal`, rounded once, at the end. Naive splitters round each share and leave a cent over or missing. This one proves it doesn't.

## Must
- Exact arithmetic until the last step, then the largest-remainder method so the cents sum exactly.
- Leftover cents go to the people with the largest remainders, ties broken by name, so the same input always gives the same output.
- Bad input (negative price, item with no one sharing it, unknown person) returns an error message, not a crash.
