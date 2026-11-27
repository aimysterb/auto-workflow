# Your step: implement one ticket

$ticket

Read the existing code first so your change fits what is there. Implement the ticket and nothing beyond it, and prefer the simplest design that meets every acceptance criterion. Write tests that would fail if a criterion were not met, then run `$check` and keep working until it passes. An independent reviewer who sees only the criteria, your diff and the check result will look at this next.

End your reply with a report in a fenced `json` block, in this shape:

```json
{
  "status": "done or blocked",
  "summary": "what you built, in one or two sentences",
  "assumptions": [{"assumption": "...", "why": "...", "how_to_veto": "..."}],
  "decisions_needed": [{"question": "...", "options": "...", "recommendation": "..."}],
  "limitations": ["anything the user should know does not work or was left out"]
}
```

Use `"blocked"` only if you could not complete the ticket, and say why in `summary`. Leave a list empty when there is nothing to put in it.
