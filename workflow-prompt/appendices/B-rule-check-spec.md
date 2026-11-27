<!--
FILE:       appendices/B-rule-check-spec.md
PURPOSE:    Appendix B: what check:rules verifies and proves.
LOADED BY:  On demand / when changing rules.
SOURCE:     Master Prompt v2.2, original lines 1890-1959, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1890-1959 -->
---

## Appendix B: What `check:rules` Verifies

`scripts/verify_rules.py` (Appendix C) checks this prompt in three parts. It proves the rules are consistent, bounded, and free of dead ends. It does not prove that an agent obeys them; `check:audit` (Layer 3) measures that. `scripts/mutation_rules.py` (Appendix D) confirms the checker catches injected defects, so a pass is meaningful.

### Part A: embedded code

| ID | Property |
|---|---|
| A1-A3 | Appendices C and D each embed one tagged Python file; both compile; Appendices A-E are present in order |

### Part B: consistency of the rules

| ID | Property | Why it matters |
|---|---|---|
| B0 | The backlog (Appendix A) is present | The checks below compare the rules against it |
| B1-B3 | Phases 0-17 appear once, in order; every phase cross-reference names a real phase whose title matches what the reference claims | A wrong phase number misroutes an agent |
| B4, B4b | Phases requiring user approval are exactly {2, 3, 4, 13, 16} and all are listed as touchpoints; Phase 1 is the only touchpoint without a gate (the intake interview) | The Autonomy Contract says the touchpoint list is exhaustive |
| B5, B5b | Every layer named as the agent of a phase has that phase in its activation list; the layer diagram agrees | An agent that is not activated cannot do its phase |
| B6 | Only Tiers 1-3 and Classes A-C exist, each defined | Decision and improvement rules are closed |
| B7, B7b | Every event referenced in a rule is declared; every declared event has a producer row | Metrics and audits depend on events being emitted |
| B8 | Every skill named in backticks exists (or is one of the two NEW skills) | A reference to a missing skill fails at run time |
| B9 | Every `.md` file the main prompt names appears in the File Structure Reference | Agents need a place to write |
| B10, B10b | Every Immutable Core item is defined; Class C and the Core name the same seven items | No dangling protected reference |
| B11, B11b | Default thresholds agree between the rules and Appendix A; cadence, expiry, and rollup windows are the same number | Two numbers for one rule is a contradiction |
| B12 | The review cap is stated consistently; no unbounded review loop wording remains | The old loop is gone |
| B13-B13e | Backlog tasks cited in the rules exist; dependencies are real, acyclic, and never point to a later wave | The backlog is executable in order |
| B14-B14h | Audit rules AD-1 to AD-13 are consecutive and unique and mention only declared events; AD-6 lists exactly the touchpoint phases; the Critical list matches the table; every rule ID appears in Appendix A; the ladder has levels 0-2 only; the six models are named; a bootstrap rule exists | The run audit is precise enough to implement and cannot drift from the rules it audits |
| B15-B15c | Skill change classes A, B, C each have a gate; trigger defaults match Appendix A; skill changes are gated by `check:skills` and the ledger | The skill loop is closed and consistent |
| B16 | Every `check:` verb named is one of the six defined verbs | No reference to a check that cannot exist |

### Part C: finite-state models

Each model is explored exhaustively: every reachable state is enumerated and every property is checked in all of them. Outcomes (pass or fail, findings or none) are nondeterministic, so results hold for any behavior. For each model a mutant with the safeguard removed must be detected, or the check is vacuous.

| Model | Covers | Properties proven |
|---|---|---|
| C1 Ticket lifecycle | Phases 7-11, the Phase 10 cap, the stuck rule | Terminates (longest run 8 transitions); ends only in DONE or BLOCKED; counters never exceed 1/1/1; DONE only after a passing verification; BLOCKED always carries a queue entry |
| C2 Driver loop | Tickets with dependencies, the decision queue, handoff | Terminates; no deadlock; the user is contacted only when no ready work remains; no ticket is DONE before its dependencies; every unfinished ticket at HANDOFF traces to a queued root cause; independent work continues past a blocked ticket; a ticket parked on a Tier 3 decision never runs |
| C3 Improvement lifecycle | Classes A, B, C, EXTEND once | Every proposal terminates; Class C is never applied without approval; A and B never without a ledger entry |
| C4 Skill-change lifecycle | Skill Improvement Loop | Terminates; a skill change is never applied without a passing `check:skills` run and a ledger entry; Class C never without approval |
| C5 Enforcement ladder | Levels 0-2 | Levels never decrease or exceed 2; Tier 3 only from a violation at hook level; apart from do-nothing steps the graph is acyclic |
| C6 Rule-check gate | Layer 2 failure policy and the bootstrap rule | Terminates in RUN or HANDOFF; tickets start only after a pass or while the verb is undefined; a red result never leads to RUN; at most one automatic fix attempt |

**Why they terminate (proof sketches).**
- **C1:** Give each stage a rank: EXECUTE 0, REVIEW 1, FIX 2, VERIFY before debug 3, DEBUG 4, VERIFY after debug 5, DONE/BLOCKED 6. Every transition raises the rank, except an execution failure, which keeps it and raises the failure count, capped at 3 by the stuck rule. The pair (rank, failures) rises lexicographically, so no state repeats.
- **C2:** Each run step turns one PENDING ticket into a non-PENDING one, so the PENDING count strictly decreases. A step is always enabled: if some ticket is ready it can run, otherwise the touchpoint step is enabled. At a handoff, an unfinished ticket is either BLOCKED/WAITING (its own root cause) or PENDING with a dependency that is not DONE; following dependencies through a finite acyclic graph ends at a BLOCKED or WAITING ticket.
- **C3, C4:** EXTEND is allowed once (`ext < 1`), and a failed regression ends the proposal, so every path is finite. Ledger and approval flags are set only by the transitions that must precede application.
- **C5:** Each transition either changes nothing (a clean session) or raises (level, violation count, Tier 3 flag) lexicographically; there is no downward transition.
- **C6:** The fix-attempt counter is capped at 1, so a fix-and-recheck cycle cannot repeat.

**Traceability.** The link between rule text and model element was built by reading, not derived mechanically. Re-review it whenever a rule changes:

| Rule text | Model element |
|---|---|
| Stuck rule: same failure 3 times | C1: `exec_fail` increments the failure count; at 3, `stuck` leads to BLOCKED |
| Phases 8-10: 1 review, 1 fix, 1 debug-and-reverify | C1: counter caps; no edge from FIX back to REVIEW |
| Phase 10: BLOCKED plus a queue entry | C1: `verify_fail_capped` sets the queue flag |
| Decision queue; continue unblocked work | C2: BLOCKED and WAITING tickets do not stop independent tickets |
| Handoff when all remaining work is blocked | C2: touchpoint step with no ready ticket |
| Tier 3: do not proceed on that path | C2: WAITING tickets never run |
| Class C: propose only, user approves | C3, C4: `queue_for_user`, then `user_approves` |
| EXTEND at most once | C3, C4: `ext < 1` guard |
| A rule violated in 2 sessions moves up one level; never down | C5: `violated_promote`; no downward transition |
| One automatic fix attempt, then Tier 3 | C6: `fail_wording` once, then `fail_after_fix` |
| An undefined verb is MISSING and does not block | C6: `verb_not_defined_yet` |

**Limits.** The checks cover the classes of defect listed above, not every semantic contradiction. They do not show that agents follow the rules (Layer 3) or that existing skills behave as assumed (TODO-01). The default thresholds are not shown to be optimal; Class B experiments and the meta-review tune them. The whole process still depends on the user answering at touchpoints: the models prove the autonomous stretch ends, not that the user replies.

