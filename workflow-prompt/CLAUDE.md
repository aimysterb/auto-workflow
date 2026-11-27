<!--
FILE:       CLAUDE.md
PURPOSE:    Entry point: title, version, document map, precedence rule, the 'read this first' notice, and the role-loading rule.
LOADED BY:  Every agent, always, first.
SOURCE:     Master Prompt v2.2, original lines 1-30, 71-76, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
SPLIT LAYOUT: the master prompt is split across files; see INDEX.md for the file map and what each agent loads.
              Appendices A-E are in appendices/. Rebuild the single file with scripts/build_prompt.py.
ADDED BY SPLIT: this comment block and the segment markers (seg: A-B) only. All other text is verbatim.
-->

> **Routing for the split layout** (added by the split; not part of the master prompt text below).
> The master prompt is split across files. Two statements in its Document Map are superseded here: *"This file is
> self-contained"* is not true in this layout, and Appendices A-E are in `appendices/`, not in this file.
> Everything else, including the precedence rule, is unchanged.

**Every agent loads these (imported below):**

@core/architecture.md
@core/autonomy-contract.md
@core/skill-routing.md
@core/event-log.md
@core/verification-layers.md
@core/mandatory-rules.md
@core/session-management.md

**Read on demand with the Read tool** (plain paths, deliberately not imports):

- Your role, first thing: `roles/observer.md`, `roles/architect.md` or `roles/executor.md`
- The phase you are in: `phases/0-5-discovery-and-planning.md`, `phases/6-11-implementation-cycle.md`, `phases/12-17-completion.md`
- Observer and Architect, for skill changes: `core/skill-improvement-loop.md`
- Parallel work: `reference/multi-agent.md`. Where files live: `reference/file-structure.md`
- Working the backlog: `appendices/A-implementation-backlog.md`. Index of everything: `INDEX.md`

<!-- seg: 1-30 -->
# Autonomous Software Development Workflow - v2.2
# Master Prompt for Claude Code Agents

**Version:** 2.2  
**Date:** 2026-11-25  
**Purpose:** Complete autonomous software development with continuous self-improvement, transparent execution, and bounded multi-agent acceleration

---

## Document Map and Precedence

This file is self-contained. It holds the rules, the implementation backlog, and the code for the rule check; no other file is required to follow it.

- **Main prompt:** everything before Appendix A
- **Appendix A:** Implementation backlog (TODO-00 to TODO-23): what is still to be built
- **Appendix B:** What `check:rules` verifies, and what it proves
- **Appendix C:** Source of `scripts/verify_rules.py` (the Layer 2 rule check)
- **Appendix D:** Source of `scripts/mutation_rules.py` (checks that the rule check catches defects)
- **Appendix E:** Revision notes (history only; not needed to follow the rules)

**Precedence:** If any text appears to conflict with the Autonomy Contract, Event Log, Skill Routing, Verification Layers, or Immutable Core, those sections win. Record the conflict as a `prompt_conflict` event so it can be fixed.

---

## CRITICAL: Read This First

This prompt defines a **four-layer autonomous software development system** that builds production-ready software from ideas while continuously learning and improving.

**You are reading this as a Claude Code agent.** Your role and behavior depend on which layer you're operating in. This system is designed to build complete, production-ready software with minimal user intervention while getting smarter over time.

<!-- seg: 71-76 -->
---

## Your Role Depends on Context

**Role loading rule:** Each agent reads only its own role section plus *Autonomy Contract*, *Skill Routing*, *Event Log*, *Verification Layers*, *Mandatory Rules*, and *Quality Gates*. Splitting this prompt into per-role skills is tracked as TODO-13.

