# Workflow driver (v0)

An outer script that works through a project's tickets, launching a fresh headless agent session for each step.

```
execute -> check -> review -> [fix -> check -> [debug -> check]] -> DONE | BLOCKED
```

- At most four sessions per ticket. A ticket that still fails is BLOCKED, gets an entry in the decision queue, and the run moves on to tickets that do not depend on it.
- The driver, not an agent, runs the check command, commits, merges, and writes the event log.
- The reviewer is a separate session that sees only the ticket, the diff and the check result.
- Each ticket is built on its own branch (`wf/<id>`) and merged into the starting branch only when DONE.

## Use

```bash
.venv/bin/python driver/drive.py run <project>        # work through the ready tickets
.venv/bin/python driver/drive.py status <project>     # show ticket states
.venv/bin/python -m pytest driver/tests -q            # scenario tests (scripted agent, no model)
```

Exit status of `run`: 0 all tickets done, 2 some blocked or waiting, 3 run halted (agent unavailable, ticket limit, or cost cap).

## What a project needs

A git repository with at least one commit, a clean working tree, and two files:

- `.workflow/config.json`: `check` (required shell command, exit 0 means healthy) and optionally `run`, `exec_model`, `review_model`, `session_timeout_s`, `check_timeout_s`, `max_cost_usd`, `agent_cmd`, `exec_args`, `review_args`. Defaults are at the top of `drive.py`.
- `.workflow/tickets.json`: a list of `{id, title, description, acceptance: [...], depends_on: [...]}`.

`examples/make-toy.sh` creates a ready-made sandbox project.

## What the driver writes (all under `.workflow/`, kept out of git)

| File | Contents |
|---|---|
| `tickets.json` | ticket `status` (`todo`, `done`, `blocked`), `branch`, `blocked_reason` |
| `events.jsonl` | one line per run, ticket, session, check, decision and handoff event |
| `pending-decisions.md` | Tier 3 questions and blocked tickets, waiting for a person |
| `assumptions.md` | Tier 2 choices the agents made, each with how to veto it |
| `HANDOFF.md` | the package for the person testing the result of the latest run |
| `runs/<run>/<ticket>/` | every prompt, session transcript and check log |

To retry a blocked ticket: answer its decision, add guidance to the ticket if needed, set its `status` back to `todo`, and run again.
