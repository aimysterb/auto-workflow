<!--
FILE:       core/event-log.md
PURPOSE:    Event Log: event schema, producers, rules.
LOADED BY:  Every agent. Highest precedence.
SOURCE:     Master Prompt v2.2, original lines 375-415, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 375-415 -->
---

## Event Log (v2.2)

**Location:** `.workflow/events.jsonl` - append-only, one JSON object per line. Written by hooks wherever the platform supports them; otherwise appended manually by the acting agent. This is the Observer's source of truth.

**Required fields:** `ts`, `session`, `ticket` (or null), `phase`, `agent`, `event`.
**Common optional fields:** `skill`, `outcome` (ok | fail | partial), `retries`, `duration_s`, `check`, `tier`, `ref`, `summary`, `skill_version`, `items`.

**Event types:** `session_start`, `session_end`, `phase_start`, `phase_end`, `skill_start`, `skill_end`, `check_result`, `decision` (with tier), `escalation`, `handoff`, `user_correction`, `user_approval`, `user_question`, `feedback`, `no_skill_match`, `agent_conflict`, `improvement_applied`, `improvement_verdict`, `prompt_conflict`.

```json
{"ts":"2026-11-25T10:02:11Z","session":"S-014","ticket":"T-12","phase":7,"agent":"executor","event":"skill_end","skill":"tdd","outcome":"ok","retries":1,"duration_s":212,"check":"check:task:pass"}
```

**Event producers (every declared event has exactly one rule for who emits it and when):**

| Event | Emitted by | When |
|---|---|---|
| `session_start`, `session_end` | Hook (fallback: Observer) | Phase 0; when `session-end` completes |
| `phase_start`, `phase_end` | Hook (fallback: acting agent) | Entering and leaving each phase |
| `skill_start`, `skill_end` | Hook (fallback: acting agent) | Around every skill invocation |
| `check_result` | Hook (fallback: acting agent) | After every `check:*` command |
| `decision` | Acting agent | Every Tier 1, 2, or 3 decision (with its tier) |
| `escalation` | Acting agent | The stuck rule fires, or the Phase 10 cap is reached |
| `handoff` | `wf-run` | A handoff package is delivered |
| `user_approval` | Architect | The user approves a touchpoint item or answers a queued decision |
| `user_question` | Acting agent | Any question put to the user (the audit checks it falls at a touchpoint or a Tier 3 decision) |
| `user_correction` | `wf-feedback` (fallback: Architect) | The user corrects or rejects a deliverable |
| `feedback` | `wf-feedback` | Structured test feedback is received |
| `no_skill_match` | Acting agent | No skill fits the work at hand |
| `agent_conflict` | Architect | Parallel executors touch the same file or contradict each other |
| `improvement_applied` | Observer | A Class A or B change is applied |
| `improvement_verdict` | Observer | An experiment reaches KEEP, REVERT, or EXTEND |
| `prompt_conflict` | Any agent | Prompt text contradicts the Autonomy Contract or another rule |

**Rules:**
- Log paths, summaries, and outcomes. Never log secrets, credentials, or file contents.
- Every `user_correction` records what was corrected and which assumption or decision caused it. Corrections are the strongest learning signal.
- Events older than 5 sessions are rolled up into `METRICS.md` summaries and archived under `.workflow/archive/`.

