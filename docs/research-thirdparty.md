# What the third-party tools offer this workflow

Research done 2026-11-27 by reading `thirdparty/` (read-only; not committed here, see `.gitignore`). All five projects are MIT licensed. Copying text or code needs the MIT notice and the copyright line of each source. The parts of `claude-code-workflow-master` marked "original to this kit" name no copyright holder, so paraphrase those rather than copy them.

Verdicts: **adopt** (use nearly as is), **adapt** (good idea, reshape for one-fresh-session-per-step with the driver owning state), **skip**.

## claude-code-workflow-master (skills kit merged from ~120 skills)

Front end:
- **adopt**: spec template (`skills/spec/template.md`). Sections: intent, goals, non-goals, anti-goals, stories, success criteria (`SC1: outcome, number or pass/fail, measured by`), constraints, decisions, out of scope, left to the builder, assumptions, open questions. Every decision is marked `(user)` or `(agent's call)`; numbers the user never gave are `(proposed)`; approval is a `Status: approved DATE by X` line.
- **adopt**: builder-check (`agents/builder-check.md`, `skills/spec/SKILL.md` sections 4-6). A cold, read-only reader lists the questions a builder would still have. They are sorted into answered, minor (agent's call) and the user's. The user gets one round of at most 5 questions, ranked by what changes most, each with a recommended answer that "yes" accepts; the rest default to the recommendation and are listed.
- **adapt**: exploration interview (`skills/exploration/SKILL.md`). Covers what, who, why now, success, goals, non-goals, anti-goals, prior art, platforms, data sensitivity. Rule: "facts are your job, decisions are the user's". It is interactive; as a headless step it becomes a questions file the person answers.
- **adapt**: tickets as vertical slices (`skills/planning-with-files`). Each ticket has size S/M, at most ~4 acceptance criteria, `covers` (the SC ids it serves), `kind`, `blocked by`. The plan mode adds interfaces per task ("consumes X from T-n / produces Y used by T-m") and a self-review that every SC has a task and names match across tasks.
- **adapt**: ticket-set review: a pre-flight scan of produce/consume pairs and contradictions, with the spec as the authority. Addresses tickets that contradict each other.
- **adapt**: deterministic "floor guard" (`constraints`): flags tests skipped or deleted, thresholds loosened, suppressions added. Our "never weaken tests" rule is unchecked today.
- **adapt**: doubt pass for high-cost choices (`stack-selection`): a fresh session gets the evidence without the recommendation and argues for the runner-up.

Build loop:
- **adopt**: review severity rules (`docs/review-severity.md`): no concrete failure case, no finding; "the spec's silence is not permission"; lowering the bar is at least important.
- **adopt**: requirement trace table in review (done tested / done untested / partial / missing / wrong) and probes where the spec is silent (empty, huge, non-ASCII input; restart mid-task).
- **adapt**: scoped re-review after the single fix pass (fix range only, fixed findings only, no second fix). Today a fix pass is never reviewed.
- **adopt**: implementer report fields `concerns` and `noticed_not_touching`; debugging method (a red feedback loop first, then ranked falsifiable hypotheses, one variable at a time).
- **adopt**: assumptions carry `cost_if_wrong`; the handoff ranks them and shows the top ones first.

Back end:
- **adapt**: feedback intake (`review-gate/receiving-feedback.md`): verify each item, clarify unclear items first, feedback that conflicts with the approved spec reopens the spec.
- **adapt**: retrospective (`experience-evolution`): classify each mistake and route it (mechanical: a check; judgement: a review rule; preference: nothing); prefer a check over a rule over a reminder.

## gnhf (outer agent loop, closest relative of the driver)

- **adapt**: structured output. `claude -p --output-format stream-json --verbose --json-schema '<schema>'`, read `structured_output` from the final result event. Verified: our installed CLI (2.1.332) has `--json-schema` and `--max-budget-usd`.
- **adopt**: run each session in its own process group; on timeout SIGTERM the group, wait 3 s, SIGKILL. Today a leftover grandchild process (a dev server) can hold our stdout pipe open.
- **adopt**: git calls never prompt: `GIT_TERMINAL_PROMPT=0`, commits with `-c commit.gpgsign=false`.
- **adapt**: classify agent errors: rate limit (wait until the reported reset, do not count as failure), permanent ("credit balance is too low": abort), other (count, back off, abort after 3 in a row). Today any error halts the run.
- **adapt**: a commit rejected by a hook becomes input to the next session instead of `sys.exit`.
- **adapt**: driver-written notes per ticket and per project that later sessions read; the driver rejects an empty diff after execute.
- **adopt**: two-step Ctrl+C (finish the current step, then stop) and an end-state record.
- **adapt**: worktree per ticket for parallel work later.

## treehouse (pool of reusable worktrees)

Only relevant once tickets run in parallel: locked atomic state file, owner = pid plus start time, never reuse a dirty or unmerged worktree, kill processes whose working directory is inside a worktree before reuse.

## firstmate (supervisor agent running a crew)

- **adopt**: keep the person's request verbatim (`intent`) next to the agent-written spec in every ticket, so review cannot widen scope.
- **adopt**: decisions as structured records with the answer in the person's exact words, plus an `answer` command that re-queues the blocked work (removes the manual "set status back to todo").
- **adapt**: park on a question and resume the same session with the answer (`claude -p --resume <session_id>`).
- **adopt**: what the person sees always has the same four sections with explicit empty states: needs you, landed, underway, next. Outcomes and consequences, not mechanics; the exact command next to each action.
- **adopt**: triage of review findings by a supervisor rule: fix in-scope defects; send scope expansions to the person with requirement, proposed expansion, smallest compliant alternative, consequences, recommendation.
- **adopt**: verify every "done" against git (commit exists, tree clean, only expected paths changed).
- **adopt**: `note` (queue an idea without interrupting) and `status` (records only).
- **skip**: tmux/TUI supervision, steering inboxes, stop-hook parking (headless sessions do not need them).

## axi (principles for agent-facing CLIs)

For the driver's CLI and files: no arguments shows live state; counts and explicit empty states ("0 decisions waiting"); the next command printed next to each item; structured errors, unknown flags rejected. For agent prompts: give output tails with total size and log path; give the reviewer a diff stat up front.
