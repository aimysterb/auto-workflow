# Your step: last attempt to get the check passing

The ticket below was implemented on the current branch (see `git diff $base...HEAD`) and has already had one fix pass, yet `$check` still fails. This is the final attempt. If the check fails after it, the ticket is parked and a person decides what to do, using what you write in your report.

$ticket

Output of the failing check:

```
$failure
```

Reproduce the failure yourself before changing anything, then find the root cause. Guessing at fixes is what the previous pass may already have done. Fix the cause and run `$check` until it passes.

If you cannot get it passing, stop and leave the code in the most honest state you can. A clear account of what is wrong is worth more to the person who picks this up than a workaround.

End your reply with a report in a fenced `json` block, in this shape:

```json
{
  "status": "done or blocked",
  "summary": "the root cause and what you changed, or what you learned if it still fails",
  "options": "if still failing: the realistic ways forward",
  "recommendation": "if still failing: which option you would take and why",
  "assumptions": [{"assumption": "...", "why": "...", "how_to_veto": "..."}],
  "decisions_needed": [{"question": "...", "options": "...", "recommendation": "..."}],
  "limitations": ["..."]
}
```
