# Agent Autonomy Pyramid

Recreated 2026-12-13 from memory; the original note was not found.

A hierarchy of what an agent has available to ground its work. Each layer up
gives the agent a stronger way to check itself, so each layer up raises how much
autonomy you can grant and how trustworthy, robust and reliable the result is.
Higher layers rest on the lower ones: a dynamic environment is of little use to
an agent that has no seed docs telling it what "correct" means.

```
                      /\
                     /  \
                    / 6  \     Dynamic integration environment
                   /------\
                  /   5    \   End-to-end tests
                 /----------\
                /     4      \  Integration tests
               /--------------\
              /       3        \  Unit tests
             /------------------\
            /         2          \  Curated seed docs
           /----------------------\
          /           1            \  Reading the code
         /--------------------------\
```

| Layer | What the agent has | What it can establish | What it still cannot |
|---|---|---|---|
| 6. Dynamic integration environment | A live system it can drive: deploy, inject faults, observe, capture | Prove or kill a hypothesis by experiment; reproduce a reported bug; debug to root cause | Anything the environment does not model |
| 5. End-to-end tests | Whole-system workflows run through the real interfaces | The change works for a user-visible path | Why a path fails; cases nobody scripted |
| 4. Integration tests | Components exercised together | Contracts between components hold | Whole-system behaviour |
| 3. Unit tests | Fast, isolated checks | A function does what its test says | Whether the pieces fit together |
| 2. Curated seed docs | Intent, conventions, constraints, lessons learned | What the code is supposed to do and how work is done here | Whether the code actually does it |
| 1. Reading the code | Source only | What the code says | Intent; runtime behaviour; anything it claims is a guess |

## Reading it

- Layers 1–2 are understanding: the agent can only reason and assert.
- Layers 3–5 are fixed checks: the agent can verify against questions someone
  already thought to ask.
- Layer 6 is open-ended: the agent can ask new questions of a running system.
  This is the step from "tests pass" to "I reproduced it, found the cause, and
  showed the fix works."

Autonomy to grant follows the highest layer that exists and is trusted:

| Highest layer in place | Reasonable autonomy |
|---|---|
| 1–2 | Suggest; a person verifies everything |
| 3–4 | Make scoped changes; a person reviews behaviour |
| 5 | Ship features against known workflows |
| 6 | Investigate, debug and fix unattended |
