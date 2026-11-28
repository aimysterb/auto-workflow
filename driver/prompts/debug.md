# Your step: last attempt to get the check passing

The ticket below was implemented on the current branch (see `git diff $base...HEAD`) and has already had one fix pass, yet `$check` still fails. This is the final attempt. If the check fails after it, the ticket is parked and a person decides what to do, using what you write in your report.

$ticket

Output of the failing check:

```
$failure
```

Reproduce the failure yourself before changing anything, then find the root cause. Guessing at fixes is what the previous pass may already have done. Fix the cause and run `$check` until it passes.

If you cannot get it passing, stop and leave the code in the most honest state you can. A clear account of what is wrong is worth more to the person who picks this up than a workaround.

Your final report has these fields:
- `status`: `done`, or `blocked` if the check still fails.
- `summary`: the root cause and what you changed, or what you learned if it still fails.
- `options` and `recommendation`: if it still fails, the realistic ways forward and which one you would take and why. The person reads these to decide.
- `assumptions` (Tier 2), `decisions_needed` (Tier 3) and `limitations`, as in every step. Leave a list empty when there is nothing to put in it.
