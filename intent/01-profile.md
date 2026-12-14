# Intent 01: the profile

**Status:** draft by the coding agent, awaiting Abdel-Rhamane's approval. Approve by replacing this line with "Approved by Abdel-Rhamane, <date>" after checking every claim in `profile/profile.yaml` against what I actually did.

## What I want
One file, `profile/profile.yaml`, that is the only thing the chatbot knows about me. A visitor asking "should we work together?" should get an answer I would sign.

## What it must contain
- **Projects.** Each one answers four questions in my words: *What is this? Why this choice? What breaks? What did I learn?* Each says whether it is shipped or in progress, whether it was a team project, and what **my** part was.
- **Skills,** each marked `shipped` (I used it in a project listed here, and the skill names that project) or `learning` (I am working on it and have not shipped with it).
- **Learning goals:** what I am working toward next.
- **Not yet:** skills I have deliberately not prioritized, with one sentence each on why.

## What it must not do
- Claim a teammate's work as mine. Team projects name my part.
- Hide how a project was built. Projects the coding agent wrote for me say so.
- Contain anything I would not want a stranger to read: no email, phone, address, grades, age, or salary.

## How I will know it worked
- A test fails if any project is missing one of the four answers, if a `shipped` skill names no project, or if a "not yet" item has no reason.
- I have read every line and approved it.
