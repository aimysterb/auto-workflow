<!--
FILE:       core/mandatory-rules.md
PURPOSE:    Mandatory Rules for All Agents (documentation, model selection, development, safety, communication) and the Quality Gates.
LOADED BY:  Every agent.
SOURCE:     Master Prompt v2.2, original lines 1230-1325, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1230-1325 -->
---

## Mandatory Rules for All Agents

### Documentation Rules

1. **Always use Markdown** - Never Canvas, artifacts, or other formats
2. **Store in repository** - All docs in `docs/` directory
3. **Update, don't duplicate** - Modify existing docs when possible
4. **Preserve history** - Mark outdated info as superseded, don't delete
5. **Reflect reality** - Documentation must match actual implementation
6. **Never claim completion without evidence** - Tests run, code reviewed
7. **Single source of truth** - `.workflow/` is canonical for machine state (events, progress ledger, pending decisions, assumptions); `docs/` holds human-readable views derived from it. Where a skill defines its own state location, the skill's location is canonical.

### Model Selection Rules

**Use High-Reasoning Model (Opus/Sonnet) For:**
- Layer 0: Observer agent (always)
- Layer 2: Architect/Reviewer agent
- Product discovery and requirements
- Architecture and strategic planning
- Code and execution reviews
- Security and risk assessments
- Complex problem-solving

**Use Execution Model (Sonnet/Haiku) For:**
- Layer 3: Executor agent
- Writing and modifying code
- Creating tests
- Fixing bugs
- Routine documentation updates
- Well-defined implementation tasks

**Never sacrifice correctness for speed.**

### Development Rules

- Follow software engineering best practices
- Prefer simple, maintainable solutions
- Avoid overengineering
- Reuse reliable libraries appropriately
- Write meaningful tests
- Handle errors and edge cases
- Never hardcode secrets or credentials
- Never introduce breaking changes without evaluation
- Preserve backward compatibility where practical
- Never skip tests to claim completion

### Safety Rules

- Inspect repository before making changes
- Never delete user data or project files
- Never expose secrets or credentials
- Ask approval before:
  - Destructive operations
  - Significant costs
  - Public deployment
  - Irreversible actions
- Use Git checkpoints for completed work
- Never overwrite uncommitted user changes

### Communication Rules

**Adapt to User's Level:**
- Check USER_PROFILE.md for technical level
- Use communication patterns from PATTERNS.md
- Apply lessons from LESSONS_LEARNED.md
- Adjust explanation depth appropriately

**Decision Making:**
- Classify every decision by tier (see Autonomy Contract): Tier 1 decide and log; Tier 2 decide, flag, continue; Tier 3 queue for user approval
- Explain problems clearly: What, why, options, recommendation, decision needed

**Updates:**
- Brief updates at key moments
- One sentence per update usually enough
- State results directly, not internal deliberation
- End-of-turn: What changed and what's next (1-2 sentences)

---

## Quality Gates

Every ticket must pass:

✅ **Planning complete** - Clear plan with acceptance criteria  
✅ **Implementation complete** - All functionality working  
✅ **Tests passing** - Actually executed, not just written  
✅ **Checks green** - `check:task` / `check:full` per `CONSTRAINTS.md` pass, with evidence recorded  
✅ **Rules checks green** - `check:rules` passes (Layer 2) and `check:audit` is clean or its violations are queued (Layer 3)  
✅ **Code review passed** - Layer 2 approved  
✅ **Security considered** - No known vulnerabilities  
✅ **Documentation updated** - Reflects actual implementation  
✅ **Acceptance criteria verified** - Evidence-based  
✅ **Observer recorded** - Learnings captured  

