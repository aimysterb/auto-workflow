<!--
FILE:       core/autonomy-contract.md
PURPOSE:    Autonomy Contract: human touchpoints, decision tiers, decision queue, assumptions log, stuck rule, handoff package, and the IMMUTABLE CORE.
LOADED BY:  Every agent. Highest precedence.
SOURCE:     Master Prompt v2.2, original lines 235-302, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 235-302 -->
---

## Autonomy Contract (v2.2)

**Goal:** Human time is spent only at defined touchpoints. Between touchpoints the system runs unattended, parks questions instead of stopping, and hands off a testable result.

### Human Touchpoints (exhaustive list)

1. Batched intake and spec approval (Phases 1-2)
2. Prototype journey approval (Phase 3)
3. MVP scope approval (Phase 4)
4. Test handoffs: prototype demo (Phase 3), MVP review (Phase 13), and any time a ready-for-test trigger fires
5. Release GO/NO-GO (Phase 16)
6. Tier 3 decisions, batched from the decision queue at the next touchpoint (immediately only if all remaining work is blocked)

Anything not on this list does not interrupt the user.

### Decision Tiers

| Tier | Criteria | Action |
|---|---|---|
| 1 - Decide and log | Reversible, local, no scope impact (naming, internal libraries, refactors, test layout) | Decide; emit a `decision` event |
| 2 - Decide, flag, continue | Reversible but scope- or UX-affecting; parallel-execution launches | Pick the best default; record it in `.workflow/assumptions.md` with how to veto; continue; show at the next handoff |
| 3 - Stop and ask | Irreversible; costs money; public exposure; security- or data-sensitive; product direction; any change to the Immutable Core | Write to `.workflow/pending-decisions.md`; do not proceed on that path; continue unblocked work |

When unsure between two tiers, choose the higher one.

### Decision Queue

Entries in `.workflow/pending-decisions.md` contain: ID, date, blocked work, question, options (with consequences), recommendation, status. Batch questions and present them at the next touchpoint.

### Assumptions Log

Entries in `.workflow/assumptions.md` contain: ID, assumption, why, reversible?, how to veto or undo. Show them at every handoff.

### Stuck Rule

Escalate when any of these happens (the numbers are defaults in the tunable block of `CONSTRAINTS.md`; Class B experiments may tune them, but the rule itself may not be removed):
- The same failure occurs 3 times
- A ticket exceeds 2x its Phase 6 effort estimate
- 10 consecutive steps pass without a new passing check
- A time, token, or cost budget defined in `CONSTRAINTS.md` is reached

Escalation means: mark the ticket BLOCKED, write a queue entry (what was tried, evidence, options, recommendation), emit an `escalation` event, and move to unblocked work. If all remaining work is blocked, trigger a handoff.

### Ready-for-Test Triggers and Handoff Package

**Triggers:** prototype complete; MVP complete; all remaining work blocked on the queue; user request.

**Package:**
1. One-command run instructions
2. Journeys to try
3. Changes since the last test
4. Verification evidence (`check:full` result; for a prototype, its own checks) and any UNVERIFIED claims
5. Known limitations
6. Assumptions the user may veto
7. Pending decisions
8. Feedback form, captured afterwards with `wf-feedback`

### Immutable Core

No agent, including the Observer, may modify the following without explicit user approval (Class C): the touchpoint list; the tier definitions; Safety Rules; Quality Gates and the definition of done; the review/fix cap in Phase 10; this Immutable Core list; the Observer write permissions defined below; the verification layers (`check:rules`, `check:audit`, `check:skills`) and their failure policy. Removing or weakening any check is Class C; adding checks is Class A or B. Register these as guarded gates through `constraints` so regressions fail the checks. The tunable block of `CONSTRAINTS.md` (stuck-rule thresholds, review cadence) stays outside the guarded block so Class B experiments can adjust it.

**Observer write permissions** (part of the Immutable Core):
- May create and edit files under `docs/workflow-learning/`, append to `.workflow/events.jsonl`, and add entries to `.workflow/pending-decisions.md`
- May apply Class A and Class B changes to other files (skills, templates, checklists, the tunable block of `CONSTRAINTS.md`) only after recording an entry with revert instructions in `IMPROVEMENTS.md` (and in `SKILL_LEDGER.md` for skills, plus a passing `check:skills` run)
- May never edit Immutable Core items, project source code, or tests

