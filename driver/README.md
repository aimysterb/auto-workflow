# wf: the workflow driver

You say what to build; agents work out how. `wf` runs every step as a fresh headless agent session and stops only when you are needed.

```
idea -> intake -> (you answer) -> spec: write, cold check, revise -> (you answer) -> (you approve)
     -> plan (not built yet) -> build: per ticket execute, check, review, [fix, [debug]] -> handoff
```

## Use

```bash
bin/wf new ../my-app "What I want, in my own words."   # creates the project, runs intake, shows its questions
cd ../my-app
wf                        # what is waiting for you (same as `wf status`)
wf answer D-1 yes         # accept the recommendation
wf answer D-2 "my words"  # or answer in your own words
wf run                    # do all the work that does not need you
wf feedback "change X"    # revise the draft spec
wf approve                # approve the spec
```

`bin/wf` runs the driver with this repository's `.venv`; put `bin/` on your `PATH` to type `wf`. Outside a project directory, add `-C <dir>`. Exit status of `run`: 0 nothing left to do, 2 waiting on you, 3 stopped (agent unavailable, a cap reached, or a step that must be retried).

Tests: `.venv/bin/python -m pytest driver/tests -q` (scripted agent, no model).

## Where you come in

| When | What you do |
|---|---|
| After intake | Read `.workflow/understanding.md`; answer at most five questions, each with a recommendation. |
| After the spec is drafted | Answer at most five more, only if a cold reader found things only you can decide. |
| Spec ready | Read `docs/SPEC.md`, then `wf approve` or `wf feedback "..."`. |
| A ticket asks a Tier 3 question or gets stuck | Answer its decision; the ticket goes back in the queue with your answer as guidance. |
| After a build run | Try the result using `.workflow/HANDOFF.md`. |

## What the driver owns

The driver, never an agent, runs git, the check command and every merge, and keeps all state:

| File | Contents |
|---|---|
| `.workflow/config.json` | settings; see `DEFAULTS` in `core.py` |
| `.workflow/idea.md` | your request, word for word |
| `.workflow/state.json` | the current stage |
| `.workflow/decisions.json`, `DECISIONS.md` | questions for you and your answers (the `.md` is the readable view) |
| `.workflow/assumptions.md` | choices agents made that you may veto |
| `.workflow/tickets.json` | tickets and their `status`, `branch`, `guidance` |
| `.workflow/events.jsonl` | one line per stage change, session, check, decision, answer and handoff |
| `.workflow/HANDOFF.md` | the package for testing the latest build run |
| `.workflow/runs/<run>/<step or ticket>/` | every prompt, session transcript and check log |
| `docs/SPEC.md` | the specification (committed; approval is a `Status: approved` line) |

All of `.workflow/` stays out of git through `.git/info/exclude`.

## Sessions

- Every session gets `--json-schema` for its report, so the driver reads structured output, not prose.
- Sessions are isolated from the user's own Claude settings and MCP servers (`isolate`), run at `effort` (default `high`), and may be capped per session (`session_max_usd`) and per run (`max_cost_usd`).
- Each session runs in its own process group. A session that times out is killed with everything it started. One that exits but leaves a process holding its output (a dev server) is cut off after a short grace period.
- Read-only steps (intake, the spec's cold check, review) are rejected and undone if they change anything. Spec steps may change only `docs/SPEC.md`.
- Git never prompts (`GIT_TERMINAL_PROMPT=0`) and never signs.
