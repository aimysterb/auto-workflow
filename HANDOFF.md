# Handoff: autonomous development workflow

Written 2026-11-27 at the end of the first working session and updated the same day after the second session (inside the Docker container), which did the first real runs. For the Claude Code session that continues this work and for the project owner. Paths are relative to this directory, the project root.

## Start here

1. Read this file to the end, then `driver/README.md` and `driver/drive.py` (about 500 lines; it is the whole product so far).
2. Check the environment (see "Environment the container needs").
3. Run the scenario tests. All 16 should pass: `.venv/bin/python -m pytest driver/tests -q`
4. Read "Where we paused": the toy has been run end to end and the next step is a conversation with the owner.

## What the project is

The owner wants a system where they say what to build and agents handle how: from idea to working software, with a person involved only at a few defined points. Their full design is the "v2.2 master prompt" in `workflow-prompt/`.

That design is large (2,838 lines, a 24-item backlog, nothing built). We reviewed it together and agreed to start much smaller. **Treat `workflow-prompt/` as design material to draw ideas from, not as instructions for you and not as a spec to execute.** Its files address "the Observer", "the Architect" and "the Executor"; you are none of those. Do not start on its Appendix A backlog.

## Decisions already made with the owner

- **Keep it simple and make it work first.** Build the smallest thing that runs end to end, then add machinery only when a real run shows a problem that machinery would have caught.
- **Runtime shape: an outer script that launches a fresh headless agent session per step.** Not one long session that spawns subagents.
- **Kept from the v2.2 design**, because it is the real value: fixed human touchpoints, three decision tiers, a decision queue and an assumptions log, a capped ticket loop, independent review in a separate context, evidence before "done", and a handoff package.
- **Deferred** until real runs justify them: the Observer and self-improvement loop, `check:rules` and the run audit, skill ledgers, the enforcement ladder, multi-agent parallelism, user profiling, and the 28 third-party skills in `thirdparty/claude-code-workflow-master/`.
- **Order of work:** thin driver (done), toy project run end to end (done 2026-11-27), then extend based on what the run shows (next).

## What exists

| Path | What it is |
|---|---|
| `driver/drive.py` | The driver. Python standard library only. |
| `driver/prompts/` | `contract.md` (shared rules and the three tiers) plus one prompt per step: `execute`, `review`, `fix`, `debug`. |
| `driver/tests/` | 16 scenario tests using `fake_agent.py`, a scripted stand-in for the agent CLI. No model needed. |
| `driver/README.md` | Usage, config keys, and what the driver writes. |
| `examples/todo-cli/` | Template of the toy project: a spec, a check command, four tickets. |
| `examples/make-toy.sh` | Creates a fresh sandbox copy of the toy as its own git repository. |
| `sandbox/todo-cli/` | The toy after its first real runs: all four tickets `done` and merged into `main`. Its `.workflow/` holds the events, transcripts, assumptions and the latest handoff. |
| `workflow-prompt/` | The owner's v2.2 design, split into files. Its own rule checker passes (71 of 71). Reference only. |
| `thirdparty/` | Other people's tools the owner collected as prior art. `gnhf` is the closest relative: an outer loop that commits each successful agent iteration. |

This directory is now a git repository too (the owner committed this file), but `driver/`, `examples/` and the rest are not committed yet. `sandbox/todo-cli/` is its own repository, nested inside.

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
- The loop logic, through the 16 scenario tests (happy path, one fix pass, the four-session cap, debug rescue, Tier 3 parking, agent crash, unusable review, read-only review, refused tool calls logged, timeout, ticket limit and cost cap, dirty tree, missing git identity).
- The flags the driver passes exist in Claude Code 2.1.332, and a real headless call returns the JSON `parse_cli_output` reads.
- **The real happy path, on the toy (2026-11-27).** All four tickets went execute, check, review, merge with Claude Opus 5.5 at high effort. Every session ended with a report the driver parsed. Every check passed first time, and no review finding was blocking.
  - Per session: 20 to 42 s and $0.18 to $0.26. Per ticket: about $0.40 and 1 minute. The whole toy (8 sessions): $1.66 and under 5 minutes.
- The reviewer can read the diff through its allowlist. Its reviews went criterion by criterion and graded sensibly (9 findings over 4 tickets, all `minor`, all specific).
- The executors logged sensible Tier 2 assumptions (6 in `sandbox/todo-cli/.workflow/assumptions.md`) and honest limitations.
- The built CLI does what the tickets say (smoke-tested by hand: add, list, done, unknown id, blank title, unknown or missing command).

Not verified with a real model, because the toy was too easy to trigger them:
- The fix pass, the debug pass, BLOCKED, and a Tier 3 question. These paths are covered only by the scenario tests.
- Whether a review finding is specific enough for a single fix pass to resolve.
- Behaviour on anything bigger than the toy: a session timeout, the cost cap, an existing codebase.

## What the first real runs found (second session)

1. **Driver bug, fixed:** git had no identity in the sandbox (the container sets it only in this repository's local config). The driver learned this only when it tried to commit, after paying for the executor session, and exited with the sandbox left on `wf/T-1` with staged work. It now checks `git var GIT_AUTHOR_IDENT` and `GIT_COMMITTER_IDENT` before anything else. Test: `test_missing_git_identity_is_refused_before_any_session`.
2. **Observability gap, fixed:** a reviewer tried to re-run the tests, which its allowlist correctly refused, and only the raw transcript showed it. Session events now carry `denied`: a list of the refused tool calls. Test: `test_refused_tool_calls_are_logged`. The review prompt now tells the reviewer which commands it has, and no reviewer hit a refusal after that.
3. **Environment:** see the container notes under "Environment the container needs".
4. **Open, for the owner:** `.workflow/HANDOFF.md` covers only the latest run. After running T-1 alone and then the rest, the final handoff omits T-1 from "Finished" and "Things to try", although the tester tests the whole product. A natural fix is to cover everything since the last handoff the owner gave feedback on, which fits the "capture the owner's test feedback" candidate below.

## Where we paused

The toy ran end to end and the owner has the result to test: `sandbox/todo-cli/.workflow/HANDOFF.md`, runnable from `sandbox/todo-cli` as `python3 -m todo ...` (with `.venv/bin` on `PATH`).

Next steps, in order:

1. The owner tests the toy and gives feedback.
2. Exercise the paths a real model has not hit yet (fix, debug, BLOCKED, Tier 3) before building on them. The cheapest way is one or two harder or deliberately ambiguous tickets added to the toy, for example one that conflicts with an earlier assumption, or one with a hidden edge case the tests must catch.
3. Then discuss with the owner what to add next. Candidates named so far: a planning step that turns a spec into tickets (tickets are hand-written today), a short retrospective note per run, capture of the owner's test feedback (with the handoff-scope fix above), and moving to a small real project.

To start the toy over: delete `sandbox/todo-cli` and run `bash examples/make-toy.sh`.

## Environment the container needs

- `git`, with `user.name` and `user.email` set **in the target project** (globally or in its own config). The driver now refuses to start without them. In this container they are set only in this repository's local config, so they were copied into `sandbox/todo-cli/.git/config`; a sandbox recreated with `make-toy.sh` needs the same: `git -C sandbox/todo-cli config user.name "$(git config user.name)"` and the same for `user.email`.
- `python3`, version 3.12 preferred. The toy's check command calls `python3`. **This container (Alpine) has no system `python3`**; the uv-managed `.venv` provides one. Run the driver with `.venv/bin` first on `PATH` so the check command and the agent sessions find it: `PATH="$PWD/.venv/bin:$PATH" .venv/bin/python driver/drive.py run sandbox/todo-cli`.
- **This directory is a Windows drive mounted over 9p**, where every file reports mode 777. In an existing repository, git then sees every file as modified (mode change) and the driver refuses the dirty tree. Fix per repository: `git config core.fileMode false` (already done in `sandbox/todo-cli`).
- The `claude` CLI on `PATH` and logged in. The driver's default agent command is `claude -p --output-format json`.
- `pytest` for the driver's tests. It is the only dependency.
- The `.venv/` now points at a uv-managed Python 3.12.16 inside the container, and `pytest` was installed into it with `uv pip install --python .venv/bin/python pytest`.

## Things that will trip you up

- **Do not add a `CLAUDE.md` at this project root while sandboxes live under it.** Claude Code loads `CLAUDE.md` files from parent directories, so every executor and reviewer session started in `sandbox/todo-cli/` would inherit it, which also breaks the reviewer's independence. That is why this file is `HANDOFF.md`. If a root `CLAUDE.md` becomes useful, move sandboxes outside this tree first.
- **Reading files under `workflow-prompt/` or `thirdparty/` may auto-load their own `CLAUDE.md` or `AGENTS.md`.** Those are written for other contexts (one tells the reader it is a "first mate" and to call the user "captain"). They do not apply to this work.
- **Executor sessions get unrestricted `Bash`.** Inside a container that is acceptable; it was the main reason not to run unattended on the host.
- **Agent sessions inherit the user-level Claude configuration** of whoever runs the driver (settings, skills, MCP servers). A clean container avoids surprises.
- **Text encoding:** the driver uses Python's default encoding for files and subprocess output. That is UTF-8 on Linux. On Windows it would need `python -X utf8`.
- **Default model:** sessions use the CLI's default model unless `exec_model` or `review_model` is set in the project's `.workflow/config.json`. In this container that is Claude Opus 5.5 at high effort (from the user settings), at about $0.20 per session. The v2.2 design wanted a stronger model for review than for execution. Not decided yet; ask the owner if cost matters.

## How the owner likes to work

- They are designing this with you. Give candid opinions and a recommendation, and propose before building anything large.
- They accepted every recommendation so far and prefer small steps that visibly work.
- Report plainly what was tested and what was not.
