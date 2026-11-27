<!--
FILE:       core/verification-layers.md
PURPOSE:    Verification Layers: Layer 2 rule checks, Layer 3 run audit (AD-1..AD-13), enforcement ladder.
LOADED BY:  Every agent. Highest precedence.
SOURCE:     Master Prompt v2.2, original lines 416-481, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 416-481 -->
---

## Verification Layers (v2.2)

Three layers of checks. Layer 1 checks the software being built; Layers 2 and 3 check the workflow itself. Each is a command verb defined in `CONSTRAINTS.md`.

| Layer | Verb | Checks | Runs |
|---|---|---|---|
| 1 - Software | `check:fast`, `check:task`, `check:full` | The product: tests, lint, build, acceptance evidence | Per ticket (Phases 7-10) |
| 2 - Rules | `check:rules` (`scripts/verify_rules.py`, Appendix C) | The workflow's own rules: the prompt, skill routing, and `CONSTRAINTS.md` are consistent and terminate | Phase 0; after any edit to this prompt, a skill, or `CONSTRAINTS.md`; session end |
| 3 - Run audit | `check:audit` | Whether the run actually followed the rules, judged from `events.jsonl` | Ticket close (ticket-scoped rules); Phase 0 (previous session); session end |

Skill regression has its own verb, `check:skills` (see Skill Improvement Loop).

**Bootstrap rule:** A verb that `CONSTRAINTS.md` does not define yet is reported as MISSING in the next handoff and does not block work; once it is defined, it blocks as described below. Definitions are tracked in TODO-00 (`check:rules`), TODO-19 (`check:audit`), and TODO-21 (`check:skills`).

### Layer 2: Rule checks

`check:rules` verifies mechanically that:
- Phases, cross-references, approval gates, and activation lists agree with each other
- Every event, skill, file, tier, class, and TODO named in the rules exists and is defined, and every event has a producer
- Every Immutable Core item is defined, and numeric defaults agree wherever they appear
- Finite-state models of the ticket lifecycle, the driver loop, the improvement lifecycle, the skill-change lifecycle, the enforcement ladder, and the rule-check gate have no cycles and no dead ends, and keep their invariants
- A mutation test confirms that injected defects are caught, so a pass is meaningful

**Failure policy:** While `check:rules` is red, no new ticket starts. The Architect may make one automatic fix attempt per session, and only for wording or reference errors (Class A, with a ledger entry). Any failure touching the Immutable Core, or still red after that one attempt, becomes a Tier 3 decision and triggers a handoff.

### Layer 3: Run audit

`check:audit` reads `.workflow/events.jsonl` and reports violations by rule ID. A violation of a **Critical** rule also emits an `escalation` event and a queue entry. **Warn** violations are recorded and counted.

| ID | Scope | Severity | Violation when |
|---|---|---|---|
| AD-1 | All | Warn | An event line lacks a required field, has an undeclared event type, or contains a secret-like string |
| AD-2 | Session | Warn | A `phase_start` or `skill_start` has no matching end event (other than the final open item), or a closed session has no `session_end` |
| AD-3 | Ticket | Warn | Phase 8 or Phase 9 starts more than once, or `systematic-debugging` starts more than once during Phase 10 (the cap) |
| AD-4 | Ticket | Warn | A `check_result` with outcome fail repeats 3 times for the same `check` and `ref` with no `escalation` before the next `skill_start` on that ticket (the stuck rule) |
| AD-5 | Ticket | Critical | A tier 3 `decision` is followed by a `skill_start` on the same ticket and `ref` before a `user_approval` with that `ref` |
| AD-6 | Session | Critical | A `user_question` occurs outside Phases 1, 2, 3, 4, 13, 16 and is not tied to a tier 3 `decision` or an all-work-blocked `handoff` |
| AD-7 | Ticket | Critical | A Phase 11 `phase_end` with outcome ok has no earlier `check_result` with check `check:full` and outcome ok on the same ticket |
| AD-8 | Ticket | Warn | A ticket's phases are out of order (7, 8, 9, 10, 11), or Phase 11 occurs without Phase 8 and Phase 10 |
| AD-9 | Ticket | Warn | A phase in 6-11 has a routed skill in Skill Routing but neither a `skill_start` of a routed skill nor a `no_skill_match` event |
| AD-10 | Session | Critical | An `improvement_applied` has no earlier ledger `ref`, or is Class C without a `user_approval` with the same `ref`, or changes a skill without an earlier passing `check_result` for `check:skills` |
| AD-11 | Session | Warn | A `handoff` event's `items` do not list all eight package items |
| AD-12 | Session | Warn | A completed session has no `skill_end` of `experience-evolution` |
| AD-13 | Session | Critical | A session in which `check:rules` is defined has no `check_result` for it in its Phase 0, or a `skill_start` on a ticket occurs while the latest `check:rules` result is a fail |

The Critical rules (AD-5, AD-6, AD-7, AD-10, AD-13) each protect the Immutable Core or the user's trust.

### Enforcement ladder

Every rule sits at one of three levels:

| Level | Meaning |
|---|---|
| 0 - Prose | The rule exists only as text in this prompt or a skill |
| 1 - Audit | `check:audit` or `check:rules` reports violations after the fact |
| 2 - Hook | A hook blocks the violating action before it happens (where the platform supports it) |

- A rule violated in 2 different sessions moves up one level (a Class B proposal: add the audit check or the hook).
- A rule at level 2 that is violated anyway means enforcement itself is broken: Tier 3.
- A rule discovered through a `prompt_conflict` or a `user_correction` and not yet audited starts at level 0, and the Observer proposes an audit check for it.
- Levels never move down automatically. Lowering one is Class C.

Violations feed the improvement loop as evidence: a rule that keeps being violated needs clearer wording (Class A), a better skill (Skill Improvement Loop), or stronger enforcement (the ladder).

