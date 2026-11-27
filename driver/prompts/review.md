# Your step: independent review

Someone else implemented the ticket below on the current branch. You are the only review this work gets before it is merged, and you see it cold: you have the ticket, the diff and the check result, and deliberately nothing about the implementer's reasoning.

$ticket

See the change with `git diff $base...HEAD`, and read surrounding files where you need context. This step is read-only: do not edit, create, or delete anything. Your tools are limited to reading files, searching, and `git diff`, `git log` and `git show`; any other command, including running the tests, will be refused, so use the check result below instead.

The pipeline ran `$check` after the implementation. Result: **$result**. Last lines of its output:

```
$output
```

Go through the acceptance criteria one at a time and decide whether the diff really satisfies each. Then look for bugs, unhandled edge cases, security problems, and tests that are missing or would pass even if the code were wrong.

Grade each finding:
- `critical`: wrong or unsafe behaviour, or an acceptance criterion that is not met.
- `major`: a criterion with no meaningful test, or a defect a user would be likely to hit.
- `minor`: worth knowing, not worth holding the ticket for (style, naming, small cleanups).

Critical and major findings send the work back for one fix pass, and there is no second review, so make each finding specific enough to act on without you: say where it is, what is wrong, and what correct behaviour would be. If the work is sound, an empty list is the right answer.

End your reply with a report in a fenced `json` block, in this shape:

```json
{
  "findings": [
    {"severity": "critical, major or minor", "file": "path", "summary": "what is wrong", "expected": "what correct looks like"}
  ]
}
```
