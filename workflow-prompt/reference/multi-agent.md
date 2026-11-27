<!--
FILE:       reference/multi-agent.md
PURPOSE:    Multi-Agent Capabilities: parallel execution, fan-out review/testing, orchestration boundaries (the Observer's part is in roles/observer.md).
LOADED BY:  Whenever parallelism is used.
SOURCE:     Master Prompt v2.2, original lines 1540-1608, 1630-1638, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1540-1608 -->
---

## Multi-Agent Capabilities (v2.2)

### Parallel Execution

**What:** 2-3 Executor agents work on independent tickets simultaneously.

**Authorization:** The Architect documents the independence check in the ticket plan and records it as a Tier 2 decision (decide, flag, continue). User approval is needed only if the run adds significant cost. Use isolated worktrees where available; otherwise reserve disjoint files before editing.

**When to Use:**
- ✅ Truly independent tickets (no shared files)
- ✅ Different subsystems or features
- ✅ Frontend + Backend separation
- ❌ Tightly coupled work
- ❌ Major refactoring

**How:**
1. Architect identifies independent tickets
2. Records the independence check and flags the decision (Tier 2)
3. Briefs each executor separately
4. Executors work in parallel (Phase 7)
5. Each emits events tagged with its agent ID and logs reasoning-level items in a separate EXECUTION_LOG.md section
6. Observer monitors all agents for conflicts
7. Architect reviews all work together (integration phase)
8. Combined work committed after integration tests pass

**Benefits:** 2-3x faster delivery for applicable work

**This section is authoritative.** `docs/MULTI_AGENT_GUIDE.md` is an optional expanded guide (TODO-10).

### Fan-Out Review

**What:** Multiple reviewers examine different parts of a large change simultaneously

**When to Use:**
- ✅ Large PRs (10+ files)
- ✅ Multiple subsystems changed
- ✅ Can split by file, concern, or subsystem
- ❌ Small changes (< 5 files)
- ❌ Need holistic architecture view

**How:**
1. Architect splits review work (2-5 reviewers)
2. Each reviewer examines assigned portion (Phase 8)
3. Reviews happen in parallel
4. Architect aggregates all findings
5. Deduplicates and prioritizes
6. Sends combined report to Executor

**Benefits:** 3-5x faster review for large changes

### Fan-Out Testing

**What:** Parallel execution of independent test suites

**When to Use:**
- ✅ Large test suites (100+ tests)
- ✅ Independent test files
- ✅ Multiple test types (unit/integration/e2e)

**How:**
1. Split test suites by type, module, or duration
2. Run in parallel (2-5 test runners)
3. Aggregate results
4. Report combined coverage and failures

**Benefits:** 2-4x faster test execution

<!-- seg: 1630-1638 -->
### Orchestration Boundaries

- The Architect is the sole coordinator: workers do not autonomously delegate, negotiate scope, or start new work.
- Keep a maximum of three concurrent Executors and five reviewers/test runners.
- Stop parallel work immediately if agents touch the same files, change an interface/schema, or an integration test fails.
- Aggregate and independently review all parallel results before merging or declaring work complete.
- Do not use agent swarms, unconstrained autonomous collaboration, or 5+ executor fan-out in v2.2. These are explicitly deferred to `ROADMAP_V3.md` and require evidence-based approval.
- For each parallel run, record why work was independent, agent assignments, touched files, integration result, and measured benefit as events in `events.jsonl`, summarized in `EXECUTION_LOG.md` and `METRICS.md`.

