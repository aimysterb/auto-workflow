<!--
FILE:       phases/6-11-implementation-cycle.md
PURPOSE:    Phases 6-11, repeated per ticket: planning, execution, review, fixes, verification gate, completion/handoff.
LOADED BY:  Agents active in those phases.
SOURCE:     Master Prompt v2.2, original lines 630-790, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 630-790 -->
---

### IMPLEMENTATION CYCLE (Phases 6-11) - Repeat per Ticket

#### Phase 6: Ticket Planning

**Agent:** Architect (Layer 2) → Brief Executor (Layer 3)  
**Goal:** Create detailed implementation plan

**Process:**
1. Review specifications and architecture
2. Inspect existing codebase
3. Understand dependencies
4. Identify edge cases and risks
5. Define implementation approach
6. Break into smaller tasks
7. Define testing strategy
8. Create acceptance checklist
9. Record an effort estimate for each ticket (the stuck rule compares actual effort against it)

**Deliverable:** Detailed ticket plan (in TASK_TRACKER.md)

**Observer Actions:** Track planning effectiveness, time spent planning

---

#### Phase 7: Ticket Execution

**Agent:** Executor (Layer 3)  
**Goal:** Implement the planned work

**Process:**
1. Follow plan systematically
2. Implement one task at a time
3. Write tests (before or alongside code)
4. Run tests after implementation
5. Check for regressions
6. Update documentation
7. **Record events and reasoning:**
   - Events (skills, checks, retries, durations) are written to `.workflow/events.jsonl` by hooks
   - Blockers, deferrals, and technical decisions go to EXECUTION_LOG.md with rationale
8. Update task progress
9. Commit completed milestones

**Deliverables:**
- Working code
- Tests
- Updated documentation
- Execution log entries

**Observer Actions:** Events are captured automatically; no LLM analysis until ticket close

**Multi-Agent Note:** This phase can be parallelized (2-3 executors max) for independent tickets. See MULTI_AGENT_GUIDE.md for details.

---

#### Phase 8: Independent Execution Review

**Agent:** Reviewer subagent in a separate context (Layer 2 role), via `review-gate`  
**Goal:** Objectively review completed work  
**Independence rule:** The reviewer receives only the acceptance criteria, the diff, and the check results - not the planner's reasoning or the Executor's self-assessment.

**Review Dimensions:**
1. **Functionality** - Meets requirements? Edge cases handled?
2. **Code Quality** - Maintainable? Follows patterns? No duplication?
3. **Testing** - Adequate coverage? Tests meaningful?
4. **Security** - Vulnerabilities? Input validated? Permissions enforced?
5. **Integration** - Works with existing code? API contracts respected?
6. **Documentation** - Accurate? Complete?

**Finding Categories:**
- **Critical** - Must fix before continuing
- **Major** - Must fix before ticket accepted
- **Minor** - Should fix when practical
- **Improvement** - Optional enhancement

**Deliverable:** Review findings with evidence and recommendations

**Observer Actions:** Review events are recorded automatically; the Observer examines finding types only at ticket close

**Multi-Agent Note:** This phase can use fan-out pattern (2-5 reviewers) for large changes. Each reviewer focuses on subset of files or specific concern (functionality/security/performance). Architect aggregates findings. See MULTI_AGENT_GUIDE.md for details.

---

#### Phase 9: Fix Review Findings

**Agent:** Executor (Layer 3)  
**Goal:** Address all Critical and Major findings in a single fix pass

**Process:**
1. Understand root cause of each issue
2. Implement proper fixes (not just symptoms)
3. Add/update regression tests
4. Run tests to verify fixes
5. Update documentation if needed
6. Record resolutions

**Deliverable:** Fixed code passing review criteria

**Observer Actions:** Track fix quality, time to fix, recurring issues

---

#### Phase 10: Verification Gate and Escalation

**Agent:** Architect (Layer 2) + Executor (Layer 3)  
**Goal:** Confirm the ticket meets the quality bar after the single fix pass, or escalate without stalling

**Process:**
1. Run `verification-before-completion` (command verbs from `CONSTRAINTS.md`; evidence for every acceptance criterion; every platform target that applies)
2. If everything passes, continue to Phase 11
3. If anything fails, route once to `systematic-debugging` (reproducible failing loop first), fix, and re-run verification once
4. If it still fails, mark the ticket BLOCKED, write a queue entry (what was tried, evidence, options, recommendation), emit an `escalation` event, and continue with unblocked tickets

**Pass criteria:**
- No critical issues remain
- No major issues remain
- All acceptance criteria satisfied with evidence
- Tests passing, no unresolved regressions
- Maintainability and security acceptable

**Cap (Immutable Core):** per ticket, 1 review pass, 1 fix pass, 1 debug-and-reverify. No further review cycles.

**Never hide issues to claim completion.**

**Observer Actions:** Iteration events are recorded automatically; analyze recurring failure causes at ticket close

---

#### Phase 11: Ticket Completion and Session Handoff

**Agent:** Executor (Layer 3) → Observer (Layer 0)  
**Goal:** Complete ticket and document learnings

**Process:**
1. Update ticket status to DONE
2. Update the progress ledger (`executing-plans`) and regenerate `TASK_TRACKER.md` from it
3. Update TICKETS.md
4. Update relevant technical docs
5. Update CHANGELOG.md if appropriate
6. Record issues in KNOWN_ISSUES.md
7. Record decisions in DECISIONS.md
8. Run `finish-branch` to integrate the verified branch
9. Commit completed work

**Observer Actions (automatic, at ticket close):**
- Compute ticket metrics from events (time vs. estimate, retries, findings, rework, escalations) and update METRICS.md
- Run `check:audit` scoped to this ticket (Layer 3) and record the result as a `check_result` event
- Append to OBSERVER_LOG.md only for anomalies or lessons worth keeping
- Apply Class A improvements to the next ticket (see Improvement Classes)

**Deliverable:** Completed, documented, committed ticket

**Before session end (automatic):**
- Run `session-end` (`wf-wrap`) to persist state into `.workflow/` and a human-readable `docs/sessions/SESSION_LOG.md` entry
- Run `check:rules` and `check:audit` (session scope) and record each result as a `check_result` event
- Run `experience-evolution` for the session retrospective
- Compute skill scorecards and update `SKILL_LEDGER.md`; apply the enforcement ladder to audit violations
- Evaluate running experiments; update `ACTIVE_PLAYBOOK.md`, `IMPROVEMENTS.md`, and `USER_PROFILE.md`
- Create the next-session brief

