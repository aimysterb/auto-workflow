<!--
FILE:       appendices/E-revision-notes.md
PURPOSE:    Appendix E: revision notes (history only).
LOADED BY:  Never needed to follow the rules.
SOURCE:     Master Prompt v2.2, original lines 2804-2838, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 2804-2838 -->
---

## Appendix E: Revision Notes (History Only)

These notes record how v2.2 differs from v2.1. They are not needed to follow the rules above.

**What changed from v2.1:** v2.2 makes the workflow autonomous between defined human touchpoints, replaces self-reported logging with a hook-written event log, adds experiment-based self-improvement (including a meta-review of the Observer itself), routes work through the repository's existing skills, and fixes internal inconsistencies. It also adds explicit checks on the rules themselves (`check:rules`) and on whether runs followed them (`check:audit`), and a loop that versions, measures, and improves skills over time. Sections added: *Autonomy Contract*, *Skill Routing*, *Skill Improvement Loop*, *Event Log*, *Verification Layers*, *Improvement Classes*, *Learning Loops and Meta-Review*.

### Conflicts resolved in v2.2

| # | v2.1 conflict | v2.2 resolution |
|---|---|---|
| 1 | "Max 3 review cycles" vs. the `review-gate` skill's single fix pass | Per ticket: 1 review pass, 1 fix pass, 1 debug-and-reverify (Phases 8-10). Still failing: mark BLOCKED, queue a decision, continue other work |
| 2 | Observer per-phase analysis duplicated `session-end` / `experience-evolution` | Deterministic metrics from events at phase/ticket close; one qualitative retrospective per session via `experience-evolution`; state persistence only via `session-end` |
| 3 | Observer "always runs in background" vs. agents that only run when invoked | Checkpoint-triggered, fed by a hook-written event log; no background process assumed |
| 4 | User approval before parallel execution vs. "minimal intervention" | Independence check is documented and treated as a Tier 2 decision; approval only if cost is significant |
| 5 | `docs/sessions/SESSION_LOG.md` vs. the skills' `.workflow/` | `.workflow/` is canonical for machine state; `docs/` holds human-readable views derived from it |
| 6 | `TASK_TRACKER.md` vs. the `executing-plans` progress ledger | The skill's ledger is canonical; `TASK_TRACKER.md` is derived (exact paths reconciled in TODO-02) |
| 7 | Executor self-reported log vs. the Observer's need for reliable data | `events.jsonl` is the source of truth; `EXECUTION_LOG.md` holds only reasoning-level items |
| 8 | Loading six learning files at every activation | Load `ACTIVE_PLAYBOOK.md` by default; open other files on demand |
| 9 | Observer may rewrite workflow rules vs. fixed safety rules | Immutable Core; Class C changes need explicit user approval |
| 10 | Improvement "Decision: Claude autonomous / User approval" was undefined | Improvement Classes A/B/C |
| 11 | Unmeasurable metrics (engagement /10, clarity /10, satisfaction) | Replaced by observable interaction metrics |
| 12 | Phase 10 was both "final validation" (Layer 2 list) and "repeat review/fix" | Phase 10 is the Verification Gate and Escalation |
| 13 | "Fresh perspective" review by the same Architect that planned the work | Separate reviewer context that sees only criteria, diff, and check results |
| 14 | Prototype approval gate vs. "minimal intervention" | Gate kept deliberately and listed as a human touchpoint |

### Other fixes
- Version/footer mismatch (header said v2.1, footer said v2.0)
- Phase cross-references: fan-out review now cites Phase 8 (was 7); parallel executors cite Phase 7 (was 6); Executor "Implementation" is Phase 7 (was 6) and "Bug Fixes" Phase 9 (was 8); Architect "Planning" is Phases 5-6 (was 3-4); Phase 10 no longer says "Repeat Phases 7-8"
- File structure now lists `PROTOTYPE_SCOPE.md`, `UX_VALIDATION.md`, `MULTI_AGENT_GUIDE.md`, `ROADMAP_V3.md`, and the `.workflow/` directory
- "17-Phase" heading now states that Phase 0 exists
- Role-specific loading rule added to cut context cost

Implementation work for v2.2 is tracked in Appendix A.
