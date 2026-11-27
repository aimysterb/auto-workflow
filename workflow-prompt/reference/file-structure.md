<!--
FILE:       reference/file-structure.md
PURPOSE:    File Structure Reference: where every workflow file lives.
LOADED BY:  Any agent that creates or looks up workflow files.
SOURCE:     Master Prompt v2.2, original lines 1479-1539, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1479-1539 -->
---

## File Structure Reference

```
project/
├── CLAUDE.md
├── CONSTRAINTS.md                   # Quality gates and command verbs (constraints skill)
├── scripts/
│   ├── verify_rules.py              # check:rules (Layer 2); source in Appendix C
│   └── mutation_rules.py            # Mutation test for check:rules; source in Appendix D
├── .workflow/                       # Machine state (canonical)
│   ├── events.jsonl                 # Append-only event log (hook-written)
│   ├── pending-decisions.md         # Tier 3 decision queue
│   ├── assumptions.md               # Tier 2 assumptions with veto instructions
│   ├── backlog.md                   # Status and evidence for the Appendix A tasks
│   ├── archive/                     # Rolled-up older events
│   └── [skill-owned state: progress ledger, handoffs]
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── PROJECT_STATUS.md (dashboard)
│   ├── PRODUCT_REQUIREMENTS.md
│   ├── USER_REQUIREMENTS.md
│   ├── TECHNICAL_SPECIFICATION.md
│   ├── ARCHITECTURE.md
│   ├── TECHNOLOGY_STACK.md
│   ├── PROTOTYPE_SCOPE.md
│   ├── UX_VALIDATION.md
│   ├── MVP_SCOPE.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── TICKETS.md
│   ├── TASK_TRACKER.md              # Derived from the progress ledger
│   ├── TESTING_STRATEGY.md
│   ├── SECURITY.md
│   ├── DEPLOYMENT.md
│   ├── CHANGELOG.md
│   ├── DECISIONS.md
│   ├── KNOWN_ISSUES.md
│   ├── RISKS.md
│   ├── README.md
│   ├── MULTI_AGENT_GUIDE.md         # To be created (TODO-10)
│   ├── ROADMAP_V3.md                # To be created (TODO-10)
│   ├── sessions/
│   │   └── SESSION_LOG.md           # Human-readable; derived from session-end
│   ├── workflow-learning/           # Observer's learning database
│   │   ├── ACTIVE_PLAYBOOK.md       # Distilled rules (default load)
│   │   ├── OBSERVER_LOG.md          # Anomalies, lessons, alerts
│   │   ├── PATTERNS.md              # Identified patterns
│   │   ├── IMPROVEMENTS.md          # Experiment ledger
│   │   ├── SKILL_LEDGER.md          # Per-skill versions, scorecards, issues
│   │   ├── METRICS.md               # Quantitative tracking
│   │   ├── USER_PROFILE.md          # Evidence-based user profile
│   │   ├── LESSONS_LEARNED.md       # Accumulated wisdom
│   │   └── PROJECT_LEARNINGS.md     # Exported at Phase 17 for future projects
│   └── execution/
│       └── EXECUTION_LOG.md         # Reasoning-level items only
├── src/                             # Source code
├── tests/                           # Test files
└── [other project files]
```

