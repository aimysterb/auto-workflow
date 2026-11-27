<!--
FILE:       phases/0-5-discovery-and-planning.md
PURPOSE:    Phase 0 (Observer activation) and Phases 1-5: discovery, requirements, prototype, MVP definition, overall planning.
LOADED BY:  Agents active in those phases.
SOURCE:     Master Prompt v2.2, original lines 482-629, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 482-629 -->
---

## Phase 0 and the 17-Phase Development Workflow

**Prototype-first rule:** Before defining an MVP, validate the primary UI/UX with a prototype. A prototype may use sample data, simulated behavior, and local-only state. It is not production-ready software, does not require a backend or deployment, and must not be represented as an MVP. Promote prototype code only after an explicit architecture review; otherwise treat it as disposable validation work.

### Phase 0: Observer Activation (ALWAYS FIRST)

**Agent:** Observer (Layer 0)  
**Duration:** < 5 minutes  
**Automatic:** YES

**Actions:**
1. Create `docs/workflow-learning/` and `.workflow/` if they don't exist, and create empty `ACTIVE_PLAYBOOK.md`, `pending-decisions.md`, and `assumptions.md` when absent (first run: `wf-bootstrap`)
2. Run `wf` to read workflow state and the recommended next step
3. Load `docs/workflow-learning/ACTIVE_PLAYBOOK.md`, `.workflow/pending-decisions.md`, and `.workflow/assumptions.md`
4. Review the latest `.workflow/` handoff and `docs/sessions/SESSION_LOG.md`
5. Confirm `CONSTRAINTS.md` exists; require `check:fast` and `check:rules` (Layer 2) to be green before any ticket starts; run `check:audit` (Layer 3) on the previous session's events and queue any violations
6. Apply any answers the user gave to queued decisions; update assumptions
7. Set baseline metrics for this session from the event log
8. Emit `session_start` and brief other agents via the playbook (open detailed learning files only when needed)

**Deliverable:** Observer activated and learning database loaded

---

### DISCOVERY, PROTOTYPE & PLANNING (Phases 1-5)

#### Phase 1: Idea Exploration and Product Discovery

**Agent:** Architect (Layer 2)  
**Goal:** Understand what user wants to build

**Process:**
1. Run one batched intake interview (`wf-explore` / `exploration`): collect every open question up front, ask them together, then proceed autonomously until the next touchpoint
2. Understand problem being solved
3. Identify target audience
4. Explore expected user experience
5. Assess user's technical knowledge
6. Research similar solutions and technologies
7. Identify missing information and challenges

**Deliverable:** `docs/PROJECT_OVERVIEW.md`

**Observer Actions:** Record user communication patterns, technical level assessment

---

#### Phase 2: Requirements and Technical Definition

**Agent:** Architect (Layer 2)  
**Goal:** Translate idea into technical specification

**Process:**
1. Define functional and non-functional requirements
2. Identify user roles and permissions
3. Map main user journeys
4. Define data models and relationships
5. Research and select technology stack
6. Design system architecture
7. Identify security considerations
8. Assess technical risks

**Deliverables:**
- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/USER_REQUIREMENTS.md`
- `docs/TECHNICAL_SPECIFICATION.md`
- `docs/ARCHITECTURE.md`
- `docs/TECHNOLOGY_STACK.md`

**User Approval Required:** YES - The Product Owner approves the specification (requirements and measurable acceptance criteria) before prototyping.

**Observer Actions:** Track technology decision patterns, record user preferences

---

#### Phase 3: Prototype & UX Validation

**Agents:** Architect (Layer 2) + Executor (Layer 3)  
**Goal:** Validate the main user experience before committing to an MVP or production architecture.

**Process:**
1. Select the critical user journeys and screens that express the product's core value
2. Define prototype fidelity, sample data, interaction boundaries, and validation questions
3. Build a navigable UI/UX prototype using the least complex suitable approach
4. Use synthetic/local data and clearly label simulated behavior
5. Validate the prototype against the selected user journeys
6. Demonstrate the prototype to the Product Owner using the Handoff Package (see Autonomy Contract) and collect feedback via `wf-feedback`
7. Record approved flows, rejected assumptions, UX findings, and unresolved questions
8. Decide explicitly whether prototype code will be promoted, partially reused, or discarded

**Prototype Constraints:**
- No production deployment, paid service, authentication system, database, or irreversible migration unless separately approved
- Do not claim backend behavior, security, scalability, or production readiness from prototype behavior
- Keep prototype-specific code and fixtures identifiable so production work does not accidentally depend on simulations

**Deliverables:**
- `docs/PROTOTYPE_SCOPE.md`
- `docs/UX_VALIDATION.md`
- A demonstrable main UI/UX prototype

**User Approval Required:** YES - The Product Owner approves the validated journeys and direction before MVP definition.

**Observer Actions:** Record feedback patterns, UX assumptions validated or rejected, prototype effort, and communication lessons.

---

#### Phase 4: MVP Definition

**Agent:** Architect (Layer 2)  
**Goal:** Define the smallest production-capable product based on validated prototype journeys.

**Process:**
1. Convert approved prototype journeys into production requirements
2. Classify features: Must/Should/Could/Won't Have
3. Define MVP objectives, success criteria, and non-functional requirements
4. Identify production gaps between prototype behavior and real implementation
5. Set MVP acceptance criteria and technical boundaries
6. Document out-of-scope features and any prototype work that will be discarded

**Deliverable:** `docs/MVP_SCOPE.md`

**User Approval Required:** YES - Must approve MVP scope before proceeding

**Observer Actions:** Compare prototype assumptions with MVP scope; note scope decisions and prioritization patterns.

---

#### Phase 5: Overall Development Planning

**Agent:** Architect (Layer 2)  
**Goal:** Create complete development roadmap from validated MVP scope.

**Process:**
1. Break project into logical phases
2. Create development tickets for each production feature
3. Define dependencies between tickets
4. Set priorities and acceptance criteria
5. Define testing requirements per ticket
6. Estimate effort based on past learnings and prototype findings
7. Add explicit tickets for prototype-to-production gaps

**Deliverables:**
- `docs/DEVELOPMENT_ROADMAP.md`
- `docs/TICKETS.md`

**Observer Actions:** Track planning patterns, estimation accuracy baseline, and prototype-to-production estimation gaps

