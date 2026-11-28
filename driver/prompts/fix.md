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

Your final report has these fields: `status` (`done` or `blocked`), `summary` (what you changed), `assumptions` (Tier 2, each with `why` and `how_to_veto`), `decisions_needed` (Tier 3, each with `options` and a `recommendation`) and `limitations`. Leave a list empty when there is nothing to put in it.
