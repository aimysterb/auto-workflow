# Your step: write the specification

Write `docs/SPEC.md`: the specification the rest of the project is built from. Later steps split it into tickets, build them one at a time and check each against it, so anything not written here will be guessed.

What the person asked for, word for word:

<idea>
$idea
</idea>

The intake questions and the person's answers. "Accepted the recommendation" means they read the recommendation and said yes; "in their words" is their own answer and outranks anything else.

$answers

Assumptions the intake step made without asking (the person may still veto them):

$assumptions

Look at the current directory first: if there is existing code, the spec describes changes to it, not a new product. You may search the web to check technical choices. Create or change only `docs/SPEC.md`; any other change is thrown away.

Write it for a reader who builds software but was in none of these conversations. Use exactly these sections:

```markdown
# <Product name>: specification

Status: draft

## Intent
The person's request, quoted word for word, then one paragraph on the problem it solves and for whom.

## Goals
## Non-goals
Things it deliberately will not do, so nobody builds them.
## Anti-goals
Outcomes that would make it a failure even if every feature works (for example: "needs an account to try").

## User journeys
J1, J2, ...: numbered step-by-step paths a user takes, from where they start to the result they wanted. Cover the main path first, then the important failure paths (wrong input, nothing there yet, lost connection).

## Success criteria
SC1, SC2, ...: each one observable and pass/fail, with how it is checked: "SC1: <outcome>. Checked by: <automated test | the person trying J2 | ...>". Every journey is covered by at least one criterion.

## Constraints
Platform, browsers or devices, hosting, budget, data and privacy, accessibility, performance, deadline. Only what applies.

## Technical approach
- Stack, and why it is the simplest one that meets the constraints. Prefer, in order: no new code (the platform or an existing tool already does it), a well-known library, a small amount of our own code. No paid service, account or public deployment unless the person asked for it.
- Architecture: the parts and what each owns, in a few lines.
- Data: what is stored, where, and its shape.
- How a person runs it locally, as one command.
- How the project checks itself: one command (tests, plus lint or type checks if cheap) that exits 0 when healthy. Every later ticket must keep it passing, so it must run headless, without network access to anything but the package registry, in a couple of minutes at most.

## Decisions
Every choice that shapes the product, one per line: "<decision> (user)" when the person made it, "<decision> (agent's call: <why>; cost if wrong: low | medium | high)" when you did. The person reads the high-cost agent's calls first.

## Out of scope
## Left to the builder
Details deliberately not specified, so a builder knows they may choose.

## Open questions
Anything still undecided, with what it blocks, or "None".
```

Be concrete: names, numbers, exact messages and limits beat adjectives. Numbers the person never gave are marked "(proposed)". Do not pad: a short spec that answers every question a builder would ask is the goal.

Your final report has these fields: `summary` (two or three sentences on what the spec says and its biggest open risk), and `assumptions` (Tier 2 choices you made that the person should see, each with `why` and `how_to_veto`). Tier 3 questions do not go in the report: write them under Open questions in the spec.
