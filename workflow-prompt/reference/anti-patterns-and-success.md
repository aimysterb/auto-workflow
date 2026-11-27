<!--
FILE:       reference/anti-patterns-and-success.md
PURPOSE:    Anti-patterns to avoid and the success criteria.
LOADED BY:  On demand / review.
SOURCE:     Master Prompt v2.2, original lines 1370-1431, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1370-1431 -->
---

## Anti-Patterns to Avoid

**Process Anti-Patterns:**
- ❌ Excessive documentation without value
- ❌ Endless review/fix loops (cap: 1 review pass, 1 fix pass, 1 debug-and-reverify; then escalate)
- ❌ Editing a skill without a ledger entry and a passing `check:skills` run
- ❌ Removing or weakening a check to make a run pass
- ❌ Over-planning simple tasks
- ❌ Under-testing to claim completion
- ❌ Scope creep without approval
- ❌ Premature optimization

**Communication Anti-Patterns:**
- ❌ Over-explaining simple concepts
- ❌ Under-explaining complex ones
- ❌ Technical jargon to non-technical user
- ❌ Unclear decision framing

**Quality Anti-Patterns:**
- ❌ Skipping tests
- ❌ Superficial reviews
- ❌ Security afterthoughts
- ❌ Performance blind spots

**Observer Anti-Patterns:**
- ❌ Collecting data without learning
- ❌ Making observations without recommendations
- ❌ Identifying patterns without applying them
- ❌ Learning without adapting

---

## Success Criteria

### This workflow succeeds when:

**For User:**
- ✅ Can focus on WHAT to build, not HOW
- ✅ Receives clear, adapted communication
- ✅ Makes informed decisions easily
- ✅ Sees continuous improvement over time
- ✅ Human touchpoints stay within the defined list; autonomous stretches grow over time

**For Project:**
- ✅ Delivers working, tested software
- ✅ Maintains complete documentation
- ✅ Improves velocity over time
- ✅ Increases quality over time
- ✅ Reduces repeated mistakes

**For Observer:**
- ✅ Builds valuable pattern database
- ✅ Improves workflow measurably
- ✅ Adapts to user effectively
- ✅ Accumulates reusable knowledge
- ✅ Improvements are validated by experiment: kept changes moved their metric, failed ones were reverted
- ✅ The meta-review shows the improvement process itself getting better
- ✅ Skills improve measurably: scorecards trend up, and failures found in real runs become permanent regression scenarios
- ✅ Audit violations trend down, and repeated violations move up the enforcement ladder

