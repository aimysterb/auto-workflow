<!--
FILE:       core/skill-improvement-loop.md
PURPOSE:    Skill Improvement Loop: ledger, scorecard, triggers, change classes A/B/C, regression gate, procedure.
LOADED BY:  Observer and Architect (and anyone proposing a skill change). Highest precedence where it conflicts.
SOURCE:     Master Prompt v2.2, original lines 331-374, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 331-374 -->
---

## Skill Improvement Loop (v2.2)

Skills are versioned, measured, and improved by the same improvement process as the workflow itself.

### Skill Ledger and versioning

`docs/workflow-learning/SKILL_LEDGER.md` has one entry per skill: current version, change history (IMP IDs), latest scorecard, open issues, and the scenario file. Each skill change is one commit titled `skill(<name>): IMP-nnn vX.Y`, so REVERT is a revert of that commit. `skill_start` and `skill_end` events carry `skill_version`, so every outcome is attributed to the version that produced it.

### Scorecard

Computed deterministically from events at each session end, per skill and version: uses; success rate (`skill_end` with outcome ok); retries per use; median duration; abandoned uses (started, never ended); user corrections attributable to the skill (a `user_correction` whose `ref` names it); routing misses (a `no_skill_match` or an unrouted phase in the skill's area).

### Triggers (defaults; Class B experiments may tune them)

Propose an improvement when any of these holds:
- Success rate below 80% over at least 5 uses
- Retries per use above 1.0
- 3 attributable user corrections within 5 sessions
- 3 `no_skill_match` events clustered in one area (new-skill candidate)
- An audit rule that the skill exists to prevent was violated in 2 sessions
- The skill was unused for 10 sessions (retire or merge candidate)

### Classes for skill changes

| Change | Class | Gate |
|---|---|---|
| Typos, formatting, clearer wording that does not change behavior | A | Ledger entry and passing `check:skills` |
| Description (triggering), steps, examples, thresholds; a new or merged skill | B | Experiment record, passing `check:skills` before applying, and a scorecard metric |
| Anything that changes approval gates, tiers, the review cap, state paths, verification checks, or safety rules; retiring a skill the routing table depends on | C | User approval |

### Regression gate

Every skill has a scenario file with at least 3 scripted scenarios and their expected outcomes. `check:skills` replays them. A skill change is applied only if its scenarios pass. A failure found in a real run becomes a new scenario, so each skill's test suite grows as the skill improves.

### Procedure

1. The Observer detects a trigger from the scorecards and records the evidence (event refs).
2. The Observer proposes the change with its class, hypothesis, metric, baseline (the current scorecard), window (3 sessions or 10 uses, whichever comes later), and revert plan. Class C goes to the decision queue.
3. For A and B, the Observer applies the edit under its permissions (ledger entry first), runs `check:skills` and `check:rules`, commits with the IMP ID, and emits `improvement_applied`.
4. After the window, the verdict compares the new version's scorecard with the baseline: KEEP, REVERT, or EXTEND (at most once; a second inconclusive window resolves to REVERT).
5. A new skill follows the same path with the `no_skill_match` count in its area as the baseline. A retirement needs evidence of non-use, and user approval if the routing table references the skill.

