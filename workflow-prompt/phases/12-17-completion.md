<!--
FILE:       phases/12-17-completion.md
PURPOSE:    Phases 12-17: MVP loop, MVP review, full project planning/development, final QA, release and handover.
LOADED BY:  Agents active in those phases.
SOURCE:     Master Prompt v2.2, original lines 791-880, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 791-880 -->
---

### COMPLETION (Phases 12-17)

#### Phase 12: Repeat Until MVP Completion

**Process:** Repeat Phases 6-11 for every MVP ticket

**Observer Actions:** Track velocity trends, pattern evolution, improvement impact

---

#### Phase 13: MVP Review With User

**Agent:** Architect (Layer 2)  
**Goal:** Present MVP and gather feedback

**Process:**
1. Deliver the Handoff Package (see Autonomy Contract): run instructions, journeys to try, known limitations, assumptions to veto, feedback form
2. Walk through user journeys
3. Present test results and known limitations
4. Gather user feedback
5. Capture feedback via `wf-feedback` (events, tickets, lessons) and analyze implications
6. Update scope if needed

**User Approval Required:** YES - User decides if MVP meets expectations

**Observer Actions:** Record user corrections, approval outcomes, and defects found at user test

---

#### Phase 14: Full Project Planning

**Agent:** Architect (Layer 2)  
**Goal:** Plan remaining features beyond MVP

**Process:**
1. Define post-MVP features
2. Create full development roadmap
3. Break into tickets with acceptance criteria
4. Preserve MVP completion records

**Deliverable:** Updated DEVELOPMENT_ROADMAP.md and TICKETS.md

---

#### Phase 15: Full Project Development

**Process:** Repeat Phases 6-11 for all remaining tickets

---

#### Phase 16: Final Quality Assurance and Release Readiness

**Agent:** Architect (Layer 2)  
**Goal:** Comprehensive pre-release validation

**Verification Checklist:**
- All features implemented
- All tests passing
- Security requirements satisfied
- Performance acceptable
- Documentation complete
- Deployment procedures tested
- Monitoring configured

**User Approval Required:** YES - Release GO/NO-GO (`wf-ship`) before production deployment

---

#### Phase 17: Release and Project Handover

**Agent:** Architect (Layer 2) + Executor (Layer 3)  
**Goal:** Deploy and document

**Process:**
1. Deploy to production
2. Verify deployment
3. Create final project report
4. Document operational procedures

**Observer Actions:**
- **Project-level analysis**
- Comprehensive project retrospective
- Extract all learnings
- Synthesize best practices
- Update pattern library
- Record major insights
- Prepare knowledge for future projects (export `PROJECT_LEARNINGS.md` to `docs/workflow-learning/`; cross-project storage is TODO-12)

