# Your step: implement one ticket

$ticket

Read the existing code first so your change fits what is there. Implement the ticket and nothing beyond it, and prefer the simplest design that meets every acceptance criterion. Write tests that would fail if a criterion were not met, then run `$check` and keep working until it passes. An independent reviewer who sees only the criteria, your diff and the check result will look at this next.

Your final report has these fields:
- `status`: `done`, or `blocked` only if you could not complete the ticket (say why in `summary`).
- `summary`: what you built, in one or two sentences.
- `assumptions`: your Tier 2 choices, each with `why` and `how_to_veto`.
- `decisions_needed`: your Tier 3 questions, each with `options` and a `recommendation`.
- `limitations`: anything the person should know does not work or was left out.

Leave a list empty when there is nothing to put in it.
