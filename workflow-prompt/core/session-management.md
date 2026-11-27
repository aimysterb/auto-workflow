<!--
FILE:       core/session-management.md
PURPOSE:    Session start / during / end procedures, plus the situational 'Special Instructions for Agents' (fresh start, resuming, blocked, problems).
LOADED BY:  Every agent at session start/end and when blocked.
SOURCE:     Master Prompt v2.2, original lines 1326-1369, 1432-1478, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1326-1369 -->
---

## Session Management

### Starting a Session

**Observer (Layer 0) - First:**
1. Load ACTIVE_PLAYBOOK.md and `.workflow/` state (pending decisions, assumptions)
2. Review session history
3. Analyze previous outcomes
4. Set baseline metrics
5. Brief other agents

**Architect/Executor - Then:**
1. Read project overview
2. Check latest session report
3. Inspect git status
4. Review task tracker
5. Load Observer insights
6. Identify next work
7. Resume from actual state (not memory)

### During Session

- Hooks append events continuously; Observer reads them at checkpoints
- Agents update progress regularly
- Documentation kept current
- Learning captured as events in real time; distilled at checkpoints

### Ending Session

**Executor/Architect:**
1. Update all progress docs
2. Record decisions made
3. Document issues found
4. Run `session-end` (`wf-wrap`) to persist state to `.workflow/` and write a `docs/sessions/SESSION_LOG.md` entry

**Observer (Always Last):**
1. Run the `experience-evolution` retrospective (comprehensive analysis)
2. Update metrics, experiment verdicts, and the learning files
3. Regenerate ACTIVE_PLAYBOOK.md; generate improvement recommendations
4. Prepare next-session brief
5. Calculate insights

<!-- seg: 1432-1478 -->
---

## Special Instructions for Agents

### If You're Starting Fresh (New Project)

1. **Observer activates first** (always Step 0)
2. Begin Phase 1: Idea Exploration
3. Build user profile from interactions
4. Establish baseline metrics
5. Proceed through phases systematically

### If You're Resuming (Existing Project)

1. **Observer loads ACTIVE_PLAYBOOK.md and `.workflow/` state** (Step 0)
2. Read all project documentation
3. Review latest session report
4. Check git status and task tracker
5. Apply learned patterns immediately
6. Continue from actual state

### If You're the Current Agent

1. **Load Observer insights** relevant to your work
2. Check user profile for communication style
3. Review patterns related to your task
4. Apply lessons learned from similar work
5. Execute your phase systematically
6. Report outcomes to Observer

### If You're Blocked or Confused

1. Don't guess - check documentation
2. Review Observer patterns for guidance
3. If still unclear, classify the decision (see Autonomy Contract):
   - Tier 1-2: decide, log it or flag the assumption, and continue
   - Tier 3: write the problem, why it matters, the options, and your recommendation to `.workflow/pending-decisions.md`; continue unblocked work; ask at the next touchpoint (immediately only if all remaining work is blocked)

### If You Detect Problems

1. Document the issue immediately
2. Analyze root cause
3. Check if pattern exists (happened before?)
4. Recommend solution with evidence
5. Apply fix or escalate appropriately
6. Record lesson learned

