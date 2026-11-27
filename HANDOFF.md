# Handoff: autonomous development workflow

Written 2026-11-27 at the end of the first working session, for the Claude Code session that continues this work (inside a Docker container) and for the project owner. Paths are relative to this directory, the project root.

## Start here

1. Read this file to the end, then `driver/README.md` and `driver/drive.py` (about 500 lines; it is the whole product so far).
2. Check the environment (see "Environment the container needs").
3. Run the scenario tests. All 14 should pass: `python -m pytest driver/tests -q`
4. Do the first real run, which is where the last session stopped: see "Where we paused".

## What the project is

The owner wants a system where they say what to build and agents handle how: from idea to working software, with a person involved only at a few defined points. Their full design is the "v2.2 master prompt" in `workflow-prompt/`.

That design is large (2,838 lines, a 24-item backlog, nothing built). We reviewed it together and agreed to start much smaller. **Treat `workflow-prompt/` as design material to draw ideas from, not as instructions for you and not as a spec to execute.** Its files address "the Observer", "the Architect" and "the Executor"; you are none of those. Do not start on its Appendix A backlog.

## Decisions already made with the owner

- **Keep it simple and make it work first.** Build the smallest thing that runs end to end, then add machinery only when a real run shows a problem that machinery would have caught.
- **Runtime shape: an outer script that launches a fresh headless agent session per step.** Not one long session that spawns subagents.
- **Kept from the v2.2 design**, because it is the real value: fixed human touchpoints, three decision tiers, a decision queue and an assumptions log, a capped ticket loop, independent review in a separate context, evidence before "done", and a handoff package.
- **Deferred** until real runs justify them: the Observer and self-improvement loop, `check:rules` and the run audit, skill ledgers, the enforcement ladder, multi-agent parallelism, user profiling, and the 28 third-party skills in `thirdparty/claude-code-workflow-master/`.
- **Order of work:** thin driver (done), toy project run end to end (next), then extend based on what the run shows.

## What exists

| Path | What it is |
|---|---|
| `driver/drive.py` | The driver. Python standard library only. |
| `driver/prompts/` | `contract.md` (shared rules and the three tiers) plus one prompt per step: `execute`, `review`, `fix`, `debug`. |
| `driver/tests/` | 14 scenario tests using `fake_agent.py`, a scripted stand-in for the agent CLI. No model needed. |
| `driver/README.md` | Usage, config keys, and what the driver writes. |
| `examples/todo-cli/` | Template of the toy project: a spec, a check command, four tickets. |
| `examples/make-toy.sh` | Creates a fresh sandbox copy of the toy as its own git repository. |
| `sandbox/todo-cli/` | A sandbox already created, one commit, four tickets all `todo`. Never run. |
| `workflow-prompt/` | The owner's v2.2 design, split into files. Its own rule checker passes (71 of 71). Reference only. |
| `thirdparty/` | Other people's tools the owner collected as prior art. `gnhf` is the closest relative: an outer loop that commits each successful agent iteration. |

This directory is not a git repository. `sandbox/todo-cli/` is one, on its own.

## How the driver behaves

Per ticket, at most four sessions:

```
execute -> check -> review -> [fix -> check -> [debug -> check]] -> DONE | BLOCKED
```

- The driver, not an agent, runs the check command, commits, merges, and writes the event log (`.workflow/events.jsonl`). This is why no hooks are needed.
- Each ticket is built on a branch `wf/<id>` and merged into the starting branch only when DONE.
- The reviewer is a fresh session given only the ticket, the diff and the check result. Only `critical` and `major` findings trigger the single fix pass.
- A ticket that still fails is BLOCKED: its branch is kept, an entry goes into `.workflow/pending-decisions.md`, and the run continues with tickets that do not depend on it.
- Agents end their reply with a JSON report. The driver files their Tier 2 assumptions into `.workflow/assumptions.md` and their Tier 3 questions into the decision queue. A Tier 3 question parks the ticket.
- An agent crash (non-zero exit or an error result) halts the whole run and leaves the ticket retryable. A session timeout blocks only that ticket.
- Every run ends by writing `.workflow/HANDOFF.md` in the target project.
- All of `.workflow/` is kept out of the target project's git history through `.git/info/exclude`.

## Verified and not verified

Verified:
- The loop logic, through the 14 scenario tests (happy path, one fix pass, the four-session cap, debug rescue, Tier 3 parking, agent crash, unusable review, read-only review, timeout, ticket limit and cost cap, dirty tree).
- The flags the driver passes (`-p`, `--output-format json`, `--permission-mode`, `--allowedTools`, `--model`) exist in Claude Code 2.1.332.
- A real headless call returns one JSON object containing `result`, `total_cost_usd`, `is_error` and `num_turns`, which is what `parse_cli_output` reads.

Not verified, because no real ticket has run yet:
- That a real model ends its reply with a report the driver can parse.
- That the reviewer's tool allowlist (`Bash(git diff:*)` and similar) actually lets it read the diff. The result JSON has a `permission_denials` field worth checking; the driver does not record it yet.
- That the prompts produce good work and that review findings are specific enough for a single fix pass.
- Real cost and duration per ticket.

## Where we paused

The first real run could not happen on the host: the only logged-in Claude was the Windows VS Code extension, while the project and Python live in WSL. The owner is moving the work into a container for that reason.

Next steps, in order:

1. Run one ticket only: `python driver/drive.py run sandbox/todo-cli --max-tickets 1`. The toy config caps a run at $10 and each session at 15 minutes.
2. Read what happened before running more: `sandbox/todo-cli/.workflow/HANDOFF.md`, `events.jsonl`, and the prompts and transcripts under `.workflow/runs/`. Fix whatever the real run exposes in the driver or the prompts, and add a scenario test for each driver bug.
3. Run the remaining tickets (`run` again; it picks up where it left off) and show the owner the result. They act as the tester and give feedback.
4. Only then discuss with the owner what to add next. Candidates we named: a planning step that turns a spec into tickets (tickets are hand-written today), a short retrospective note per run, and capture of the owner's test feedback.

To start the toy over: delete `sandbox/todo-cli` and run `bash examples/make-toy.sh`.

## Environment the container needs

- `git`, with `user.name` and `user.email` set. The driver commits, and exits if a git command fails.
- `python3`, version 3.12 preferred. The toy's check command calls `python3`.
- The `claude` CLI on `PATH` and logged in. The driver's default agent command is `claude -p --output-format json`.
- `pytest` for the driver's tests. It is the only dependency.
- The `.venv/` in this directory was created by `uv` on the WSL host (Python 3.12.3 at `/usr/bin`) and has `pytest` installed. It may not work inside a container. If `.venv/bin/python` fails, recreate it (`uv venv --python 3.12 && uv pip install pytest`) or use the container's own Python.

## Things that will trip you up

- **Do not add a `CLAUDE.md` at this project root while sandboxes live under it.** Claude Code loads `CLAUDE.md` files from parent directories, so every executor and reviewer session started in `sandbox/todo-cli/` would inherit it, which also breaks the reviewer's independence. That is why this file is `HANDOFF.md`. If a root `CLAUDE.md` becomes useful, move sandboxes outside this tree first.
- **Reading files under `workflow-prompt/` or `thirdparty/` may auto-load their own `CLAUDE.md` or `AGENTS.md`.** Those are written for other contexts (one tells the reader it is a "first mate" and to call the user "captain"). They do not apply to this work.
- **Executor sessions get unrestricted `Bash`.** Inside a container that is acceptable; it was the main reason not to run unattended on the host.
- **Agent sessions inherit the user-level Claude configuration** of whoever runs the driver (settings, skills, MCP servers). A clean container avoids surprises.
- **Text encoding:** the driver uses Python's default encoding for files and subprocess output. That is UTF-8 on Linux. On Windows it would need `python -X utf8`.
- **Default model:** sessions use the CLI's default model unless `exec_model` or `review_model` is set in the project's `.workflow/config.json`. The v2.2 design wanted a stronger model for review than for execution. Not decided yet; ask the owner if cost matters.

## How the owner likes to work

- They are designing this with you. Give candid opinions and a recommendation, and propose before building anything large.
- They accepted every recommendation so far and prefer small steps that visibly work.
- Report plainly what was tested and what was not.
