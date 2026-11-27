# Your step: fix what the review and the check found

The ticket below was implemented on the current branch (see `git diff $base...HEAD`). It did not pass. This is the only fix pass the ticket gets and the result will not be reviewed again, so fix causes, not symptoms.

$ticket

Review findings to resolve:

```json
$findings
```

Output of the failing check (`$check`):

```
$failure
```

For each finding, understand why it happened, fix it, and add or correct a test that would have caught it. If you believe a finding is mistaken, leave the code as it is and say so under `limitations` with your reason. Run `$check` and keep working until it passes.

End your reply with a report in a fenced `json` block, in this shape:

```json
{
  "status": "done or blocked",
  "summary": "what you changed",
  "assumptions": [{"assumption": "...", "why": "...", "how_to_veto": "..."}],
  "decisions_needed": [{"question": "...", "options": "...", "recommendation": "..."}],
  "limitations": ["..."]
}
```
