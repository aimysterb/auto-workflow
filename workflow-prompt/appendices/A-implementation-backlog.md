<!--
FILE:       appendices/A-implementation-backlog.md
PURPOSE:    Appendix A: Implementation backlog TODO-00..TODO-23, ground rules, decisions made, open questions.
LOADED BY:  Whoever works the backlog.
SOURCE:     Master Prompt v2.2, original lines 1705-1889, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1705-1889 -->
---

## Appendix A: Implementation Backlog (TODO-00 to TODO-23)

**Purpose:** Everything this prompt describes but does not itself build: new skills, hooks, reconciliation with existing skills, the verification tooling, and validation runs. This appendix is part of the prompt; nothing else is needed.
**Note:** This list was designed, not implemented. Do the work; do not assume it exists.
**Status tracking:** Copy the task IDs into `.workflow/backlog.md` and record each task's status (`[ ]` todo, `[~]` in progress, `[x]` done, `[!]` blocked) and its evidence there. Do not edit this appendix to record progress.

### Ground Rules for Agents

1. Take the lowest-numbered task whose dependencies are `[x]`. Tasks marked **parallel-safe** may run concurrently within the Orchestration Boundaries (max 3 executors, disjoint files).
2. Follow this prompt. Questions go to `.workflow/pending-decisions.md` using the Decision Tiers. Do not stop the run to ask unless every remaining task is blocked.
3. Use the existing skills for this work: `source-driven` for anything about Claude Code hooks or platform behavior (mark unconfirmed claims UNVERIFIED), `tdd` for scripts, `review-gate` per task, `verification-before-completion` before marking a task done, `session-end` when stopping.
4. Do not edit the Immutable Core (touchpoints, tiers, Safety Rules, Quality Gates, the Phase 10 cap, Observer permissions). Any needed change is a Class C proposal for the user.
5. A task is done only when every acceptance check passes. Record the evidence (command output, file paths) in `.workflow/backlog.md`.
6. Skill bodies were not reviewed when this list was written. Verify assumptions about existing skills (TODO-01) before changing them.

### Decisions Already Made (do not reopen without the user)

- Review cap per ticket: 1 review pass, 1 fix pass, 1 debug-and-reverify; then BLOCKED and queued.
- `wf-run` is a **new** skill that calls `wf`; `wf` itself stays a router.
- `.workflow/` is canonical for machine state; `docs/` holds derived human-readable views.
- `events.jsonl` is the source of truth for the Observer; `EXECUTION_LOG.md` holds reasoning-level items only.
- Agents load `ACTIVE_PLAYBOOK.md` by default, not the six learning files.
- Human touchpoints are the six listed in the Autonomy Contract. Parallel execution is Tier 2, not a touchpoint.
- Defaults (tunable by Class B experiments): stuck rule 3 failures / 2x estimate / 10 steps without a new passing check; meta-review every 5 sessions; promotion at 3 evidence events; expiry after 5 sessions.
- Skill-improvement defaults (tunable by Class B experiments): skill triggers 80% / 1.0 / 3 corrections in 5 sessions / 10 sessions unused (success-rate floor, retries per use, attributable corrections, unused-skill window).
- Verification layers: `check:rules` (Layer 2: the rules are consistent and terminate), `check:audit` (Layer 3: the run followed the rules, audit rules AD-1 to AD-13), `check:skills` (skill regression scenarios). Failure policy is as written in the prompt; removing or weakening a check is Class C.
- Skills are versioned, measured by scorecards, and improved through the Skill Improvement Loop; each skill change is one commit `skill(<name>): IMP-nnn vX.Y`.

### Open Questions for the User (queue them; do not block on them)

- Q1: Are the default thresholds above acceptable?
- Q2: Where should cross-project learning live, and should it be shared across all repositories? (TODO-12)
- Q3: Should the Immutable Core list be extended?
- Q4: What time, token, and cost budgets belong in `CONSTRAINTS.md` for the stuck rule?

### Dependency Overview

| Wave | Tasks | Notes |
|---|---|---|
| A: Foundation | 00, 01, then 02 | 00 and 01 can run in parallel; 02 needs 01 |
| B: Build | 03, 04, 05, 06, 07, 09, 10, 11, 12, 14, 18, 19, 20, 21, 22, 23 | Mostly parallel-safe after 02; see each task's dependencies |
| C: Guard | 08 | After 04, 06, 09 define what must be protected |
| D: Restructure | 13 | After B and C |
| E: Validate | 15, 16, then 17 | 15 and 16 can run in parallel; 17 needs 16 |

---

### Tasks

### TODO-00: Install `check:rules` (Layer 2)
- **Priority:** P0 | **Depends on:** none | **Parallel-safe:** yes
- **Do:** Extract `scripts/verify_rules.py` and `scripts/mutation_rules.py` from Appendices C and D into the repository (the extraction snippet is in Appendix C). Register the verb `check:rules` in `CONSTRAINTS.md` so it runs `python3 scripts/verify_rules.py <path of the file containing this prompt>`, and include it in `check:fast`. Keep it passing as the prompt, the skills, and `CONSTRAINTS.md` evolve: every change to this prompt must be followed by a passing `check:rules` run.
- **Acceptance:** `verify_rules.py` exits 0 on this prompt; `mutation_rules.py` reports every mutation caught; the `check:rules` verb exists and `check:fast` fails when it fails.

### TODO-01: Audit existing skills against v2.2
- **Priority:** P0 | **Depends on:** none | **Parallel-safe:** yes
- **Do:** Read the full SKILL.md of `wf`, `wf-bootstrap`, `wf-wrap`, `session-end`, `experience-evolution`, `executing-plans`, `planning-with-files`, `review-gate`, `wf-review`, `verification-before-completion`, `constraints`, `finish-branch`, `exploration`, `spec`, `ui-design`.
- **Deliverable:** `docs/workflow-learning/SKILL_AUDIT.md` with, per skill: files it reads and writes (exact paths), outputs and ledger formats, approval gates it already enforces, overlaps with v2.2 sections, and conflicts (especially the review cap, state locations, and any approval prompts that break autonomy). Also check whether `planning-with-files` tickets carry effort estimates: Phase 6 now requires one per ticket because the stuck rule compares against it.
- **Acceptance:** every skill above has an entry; every conflict names the v2.2 section it affects and a proposed resolution; unresolved items are queued as decisions.

### TODO-02: Reconcile state paths and file layout
- **Priority:** P0 | **Depends on:** 01 | **Parallel-safe:** no
- **Do:** Using the audit, fix the canonical layout of `.workflow/` (events, pending decisions, assumptions, progress ledger, handoffs, archive) and the mapping to the derived `docs/` views (`TASK_TRACKER.md`, `SESSION_LOG.md`). Decide where `experience-evolution` writes its checks, review standards, and navigation pointers relative to `docs/workflow-learning/`.
- **Deliverable:** A short ADR (via `domain-modeling`) plus an updated File Structure Reference in this prompt (a Class A change with a ledger entry; `check:rules` must stay green).
- **Acceptance:** no file has two owners; each derived view names its source; TODO-00 lint passes.

### TODO-03: Event-log hooks and schema validator
- **Priority:** P0 | **Depends on:** 02 | **Parallel-safe:** yes (with 04-07)
- **Do:** Implement hooks that append to `.workflow/events.jsonl` for session start/end, skill start/end, and check results. Verify hook event names and payloads against current Claude Code documentation via `source-driven`. Provide a documented manual-append helper for environments without hooks. Add a schema validator (required fields, event type list, no secrets).
- **Acceptance (use `tdd`):** fixtures produce valid JSONL; the validator rejects lines missing required fields; a test with a fake token in tool input proves it is not written; hook behavior is documented with UNVERIFIED marks where docs could not confirm.

### TODO-04: Create the `wf-run` skill (autonomous driver)
- **Priority:** P0 | **Depends on:** 01, 02 | **Parallel-safe:** yes
- **Do:** Write the skill that loops `wf` -> run the recommended skill -> verify -> emit events -> repeat, implementing the Autonomy Contract: tier classification, `pending-decisions.md` and `assumptions.md` writing, the stuck rule, parallel-run independence checks (Tier 2), and handoff package generation. It must stop only at the defined touchpoints, or when all remaining work is blocked. Define how the user answers queued decisions (inline at a touchpoint), recorded as a `user_approval` event and applied in Phase 0. Require a per-ticket estimate from Phase 6; if one is missing, skip the 2x rule and emit `prompt_conflict`. Run `check:rules` at Phase 0 and apply the Layer 2 failure policy (no ticket starts while red; one automatic Class A fix attempt, then Tier 3); run `check:audit` at ticket close and session end; emit a `user_question` event for every question put to the user.
- **Acceptance:** scripted dry-run scenarios, each with expected events and files: (1) Tier 3 mid-run is queued and other tickets continue; (2) the same failure three times triggers escalation; (3) all work blocked triggers a handoff; (4) a Tier 2 choice appears in `assumptions.md` with veto instructions; (5) Tier 1 choices never prompt the user; (6) the Phase 10 cap is respected; (7) a red `check:rules` blocks every ticket start, allows one automatic fix attempt, then hands off.

### TODO-05: Create the `wf-feedback` skill
- **Priority:** P1 | **Depends on:** 01, 02 | **Parallel-safe:** yes
- **Do:** Write the skill that captures user test feedback in a fixed shape (what was tried, what broke, what surprised the user) and converts it into: `user_correction` / `feedback` events with their causal assumption or decision, new tickets, lessons for `experience-evolution`, and invalidated assumptions.
- **Acceptance:** sample feedback produces the expected events, tickets, and assumption updates; a correction with no identifiable cause is recorded as such rather than guessed.

### TODO-06: Extend `experience-evolution` with the experiment ledger and meta-review
- **Priority:** P0 | **Depends on:** 01, 02 | **Parallel-safe:** yes
- **Do:** Keep existing behavior (checks, review standards, navigation pointers, shortcut-debt ledger). Add: experiment records in `IMPROVEMENTS.md` (hypothesis, change, metric, baseline, window, verdict, revert instructions); Class A/B/C handling (Class C becomes a queue entry, never an edit); promotion and expiry rules; regeneration of `ACTIVE_PLAYBOOK.md` (max ~60 lines, each rule with evidence and last-confirmed date); a meta-review mode covering the seven questions in Learning Loops (including the skill portfolio review).
- **Acceptance:** from a synthetic ledger it emits KEEP/REVERT/EXTEND verdicts correctly; the playbook stays within the line limit; an attempted Class C change creates a pending decision and changes nothing.

### TODO-07: Extend the `wf` router
- **Priority:** P1 | **Depends on:** 01, 02, 04 | **Parallel-safe:** no
- **Do:** Make `wf` read `pending-decisions.md`, `assumptions.md`, the tail of `events.jsonl`, and stuck state; recommend `wf-run` when autonomous operation is appropriate and recommend `wf-feedback` after a test.
- **Acceptance:** router tests cover: queue non-empty, all blocked, ready-for-test, stuck, and normal progress states.

### TODO-08: Guard the Immutable Core with `constraints`
- **Priority:** P1 | **Depends on:** 04, 06, 09 | **Parallel-safe:** no
- **Do:** Register the Immutable Core items as guarded gates in `CONSTRAINTS.md` (touchpoints, tier definitions, Safety Rules, Quality Gates, the Phase 10 cap, Observer permissions, the verification layers: check verbs, failure policy, and the audit rule table) so edits fail the check without an approval marker. Keep the tunable block (stuck-rule thresholds, review cadence) outside the guarded block so Class B experiments can adjust it.
- **Acceptance:** a test edit to each core item fails `check:fast`; adding a user-approval marker lets it pass; the check runs in CI via `ci-pipeline` if a pipeline exists.

### TODO-09: Align review and verification skills with the cap
- **Priority:** P0 | **Depends on:** 01 | **Parallel-safe:** yes
- **Do:** Update `review-gate`, `wf-review`, and `verification-before-completion` so a ticket gets one review pass, one fix pass, and one debug-and-reverify, then becomes BLOCKED with a queue entry. Reviews run in a separate context that sees only acceptance criteria, the diff, and check results. Emit the relevant events.
- **Acceptance:** a failing-ticket scenario ends BLOCKED after exactly the capped steps with a complete queue entry; a passing scenario completes without extra cycles.

### TODO-10: Create `MULTI_AGENT_GUIDE.md` and `ROADMAP_V3.md`
- **Priority:** P2 | **Depends on:** none | **Parallel-safe:** yes
- **Do:** Expand the Multi-Agent Capabilities section into `docs/MULTI_AGENT_GUIDE.md` (independence check template, worktree procedure, file reservation, conflict handling, event tagging by agent ID). Write `docs/ROADMAP_V3.md` listing the deferred items (agent swarms, unconstrained collaboration, 5+ executor fan-out) with the evidence needed to approve each.
- **Acceptance:** both files exist; the guide is consistent with Orchestration Boundaries.

### TODO-11: Prototype exit check and templates
- **Priority:** P2 | **Depends on:** 01 | **Parallel-safe:** yes
- **Do:** Extend `ui-design` (or the Phase 3 path of `wf-run`) with a prototype exit check: prototype code and fixtures are labelled disposable, no backend or production claims, journeys listed. Add templates for `PROTOTYPE_SCOPE.md` and `UX_VALIDATION.md`.
- **Acceptance:** the exit check fails on an unlabelled prototype and passes on a labelled one; templates exist.

### TODO-12: Cross-project learning store (ADR)
- **Priority:** P2 | **Depends on:** 01 | **Parallel-safe:** yes
- **Do:** Write an ADR via `domain-modeling` comparing storage options (user-level directory, dedicated repository, none), the promotion path from a project's `ACTIVE_PLAYBOOK.md` to shared knowledge, and privacy handling for `USER_PROFILE.md`. This is a Tier 3 decision: queue the recommendation (Q2), do not implement until approved.
- **Acceptance:** ADR exists with a recommendation and a pending-decision entry.

### TODO-13: Split the prompt into a thin orchestrator plus role skills
- **Priority:** P1 | **Depends on:** 04, 05, 06, 07, 08, 09, 14, 19, 22 | **Parallel-safe:** no
- **Do:** Create an orchestrator `CLAUDE.md` of at most 80 lines (touchpoints, tiers, Immutable Core pointer, routing summary, pointers to skills) and per-role skills for Observer, Architect, and Executor. Keep this prompt as the reference document.
- **Acceptance:** line limit met; a checklist proves every Immutable Core item, every Autonomy Contract rule, and the verification layers survive the split; TODO-16 passes using the split version.

### TODO-14: Deterministic metrics script
- **Priority:** P1 | **Depends on:** 02, 03 | **Parallel-safe:** yes
- **Do:** Write a script that reads `events.jsonl` and updates `METRICS.md`: time vs. estimate, retries, findings, rework, escalations, interruptions per session, tier 3 queued/answered, user corrections, autonomous stretch, skill failure and skip rates, observation overhead.
- **Acceptance (use `tdd`):** fixture event histories produce the expected metrics; rollup of events older than 5 sessions archives to `.workflow/archive/` without losing totals.

### TODO-15: Meta-review dry run on synthetic history
- **Priority:** P1 | **Depends on:** 06, 14 | **Parallel-safe:** yes
- **Do:** Build a synthetic 6-session history that includes a helpful change, a useless change, and a harmful change. Run the meta-review.
- **Acceptance:** the helpful change is KEPT, the useless one expires or is reverted, the harmful one is auto-reverted; the report answers all seven meta-review questions, including the skill portfolio review.

### TODO-16: End-to-end dry run on a toy project
- **Priority:** P0 | **Depends on:** 03, 04, 05, 06, 07, 09, 14, 19, 21 | **Parallel-safe:** no
- **Do:** Run the full flow on a small toy project from intake to handoff to feedback, using a person or scripted stand-in for the touchpoints.
- **Acceptance:** zero unplanned interruptions between spec approval and the first handoff other than Tier 3 queue items; events are complete and valid; the handoff package contains all eight items; feedback becomes events, tickets, and lessons; the session-end retrospective updates the playbook. `check:rules` is green throughout; `check:audit` passes on the dry-run log, and an injected violation of a Critical rule is caught and escalated; skill scorecards are generated and `check:skills` passes. File findings as improvements in the ledger.

### TODO-17: Skill description and routing tuning
- **Priority:** P2 | **Depends on:** 16 | **Parallel-safe:** no
- **Do:** Use `no_skill_match` events, skipped skills, and misroutes from TODO-16 to rewrite skill descriptions and adjust the routing table. Record each change as a Class A or B improvement.
- **Acceptance:** each change has a ledger entry with a metric and window; a second dry run shows fewer misroutes.

### TODO-18: `USER_PROFILE.md` template and policy
- **Priority:** P2 | **Depends on:** 02 | **Parallel-safe:** yes
- **Do:** Create a template where every entry cites its evidence (stated preference or logged correction), plus procedures for the user to view, correct, and delete entries.
- **Acceptance:** an entry without evidence is rejected by the check; deletion removes the entry and any playbook rule derived solely from it.

---

### TODO-19: Implement `check:audit` (Layer 3 run audit)
- **Priority:** P0 | **Depends on:** 02, 03 | **Parallel-safe:** yes
- **Do:** Implement the audit exactly as specified in the prompt's Layer 3 table, rules AD-1, AD-2, AD-3, AD-4, AD-5, AD-6, AD-7, AD-8, AD-9, AD-10, AD-11, AD-12, AD-13. It reads `.workflow/events.jsonl` and reports violations by rule ID and severity. A Critical violation also emits an `escalation` event and a queue entry; a Warn violation is recorded and counted. Register `check:audit` in `CONSTRAINTS.md`; run it at Phase 0 (previous session), at ticket close (ticket-scoped rules), and at session end. For AD-9, read the Skill Routing table or a machine-readable copy of it.
- **Acceptance (use `tdd`):** one fully compliant fixture log passes; for each of AD-1 through AD-13 there is a violating fixture that produces exactly that rule's violation; an unfinished final session is not flagged by AD-2; severity handling works; the audit never modifies the log.

### TODO-20: Skill scorecards and `SKILL_LEDGER.md`
- **Priority:** P1 | **Depends on:** 03, 14 | **Parallel-safe:** yes
- **Do:** Extend the metrics script to compute, per skill and per `skill_version`: uses, success rate, retries per use, median duration, abandoned uses, attributable user corrections, and routing misses. Regenerate `docs/workflow-learning/SKILL_LEDGER.md` at each session end and flag skills that cross the trigger thresholds.
- **Acceptance (use `tdd`):** fixture event logs produce the expected scorecards and triggers; outcomes are attributed to the correct version after a version change.

### TODO-21: Skill scenarios and `check:skills`
- **Priority:** P1 | **Depends on:** 01, 04, 05 | **Parallel-safe:** yes
- **Do:** For each skill, write a scenario file with at least 3 scripted scenarios and their expected outcomes. Start with `wf-run`, `wf-feedback`, `experience-evolution`, `review-gate`, `verification-before-completion`, `executing-plans`, and `wf`. Implement `check:skills` to replay them and register it in `CONSTRAINTS.md`. A failure found in a real run becomes a new scenario.
- **Acceptance:** every listed skill has at least 3 passing scenarios; a deliberately broken skill makes `check:skills` fail.

### TODO-22: Skill improvement procedure in `experience-evolution`
- **Priority:** P1 | **Depends on:** 06, 20, 21 | **Parallel-safe:** no
- **Do:** Implement the Skill Improvement Loop: trigger detection from scorecards; class assignment (A, B, C); an experiment record with the current scorecard as baseline; the commit convention `skill(<name>): IMP-nnn vX.Y`; `check:skills` and `check:rules` before applying; the evaluation window; verdicts KEEP, REVERT, or EXTEND (once); revert by reverting the commit; the new-skill path (from `no_skill_match` clusters) and the retirement path; and the skill portfolio question in the meta-review.
- **Acceptance:** a dry run improves a deliberately weak skill (trigger, proposal, applied with a commit, verdict KEEP); a harmful change is reverted; a Class C skill edit becomes a queue entry and nothing is edited; editing a skill without a ledger entry makes audit rule AD-10 fire.

### TODO-23: Enforcement ladder and hooks
- **Priority:** P2 | **Depends on:** 03, 19 | **Parallel-safe:** yes
- **Do:** Track per-rule violation counts across sessions. After violations in 2 sessions, propose moving the rule up one level (Class B). Where the platform supports it, implement blocking hooks for the Critical rules (AD-5, AD-6, AD-7, AD-13), confirming hook capabilities through `source-driven` and marking anything unconfirmed UNVERIFIED. A violation of a rule already at hook level raises a Tier 3 decision. Levels never move down automatically.
- **Acceptance:** fixtures show promotion after violations in 2 sessions; a test shows a hook blocking an action on a path with an open Tier 3 decision; a test shows automatic lowering is impossible.

---

### Definition of Done for This List

- All tasks are `[x]` with evidence recorded in `.workflow/backlog.md`, or `[!]` with a queued decision.
- TODO-16 passes, and the meta-review (TODO-15) runs from real events.
- `check:rules`, `check:audit`, and `check:skills` are registered in `CONSTRAINTS.md` and pass; every skill has scenarios and a scorecard.
- The lint (TODO-00) and the Immutable Core guard (TODO-08) pass in `check:fast`.
- This prompt and any split version agree on the Autonomy Contract and Immutable Core.

