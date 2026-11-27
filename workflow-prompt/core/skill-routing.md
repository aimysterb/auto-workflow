<!--
FILE:       core/skill-routing.md
PURPOSE:    Skill Routing rules.
LOADED BY:  Every agent. Highest precedence.
SOURCE:     Master Prompt v2.2, original lines 303-330, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 303-330 -->
---

## Skill Routing (v2.2)

| Stage / Phase | Skill(s) | Human? | Exit check |
|---|---|---|---|
| Orient / resume (0) | `wf`, `wf-bootstrap` (first run) | No | `.workflow/` loaded; baseline `check:fast` and `check:rules` green |
| Intake and stack (1-2) | `wf-explore` / `exploration`, `wf-stack` / `stack-selection`, `domain-modeling` | Yes: one batched interview | Scope approved; STACK.md and ADR exist |
| Spec (2) | `spec`; `source-driven` for framework/SDK claims | Yes: approve | Measurable criteria and test seams listed |
| Prototype (3) | `ui-design` | Yes: approve journeys | Labelled disposable; journeys approved |
| MVP scope and plan (4-5) | `spec`, `planning-with-files` | Yes: MVP scope only | Tickets name files, interfaces, criteria, and check command |
| Ticket plan and execute (6-7) | `executing-plans` + `tdd`; `systematic-debugging` on failure; `security-hardening` / `performance` when flagged; `ci-pipeline` for CI tickets | No | `check:task` green; ledger updated |
| Review and fix (8-9) | `review-gate` (`wf-review`) | No | One review pass, one fix pass |
| Verification gate (10) | `verification-before-completion`; `systematic-debugging` (once) | No | `check:full` green, or ticket BLOCKED and queued |
| Close (11) | `finish-branch`, `session-end` (`wf-wrap`) | No | Branch integrated; state persisted |
| Test handoff and feedback (3, 13) | `wf-run` **(NEW)**, `wf-feedback` **(NEW)** | Yes | Handoff package delivered; feedback logged |
| Post-MVP planning and build (14-15) | `planning-with-files`, `executing-plans` loop | No | As phases 4-11 |
| Release (16-17) | `wf-ship`, `ci-pipeline`, `security-hardening` | Yes: GO/NO-GO | Release gates pass |
| Bug entry point | `wf-debug` | No | Regression test added |
| Periodic | `architecture-review` (audit) every 10 tickets (default); `experience-evolution` every session; `constraints` when gates change | No | Findings ranked; ledger updated |

**Rules:**
- Prefer an existing skill over ad-hoc behavior, and emit `skill_start` / `skill_end` events.
- If no skill fits, follow this prompt and emit `no_skill_match`; the Observer reviews these as new-skill candidates.
- Skills marked NEW are tracked in Appendix A. Until they exist, `wf` plus the Autonomy Contract govern.
- Where a skill defines its own outputs or state locations, the skill owns them; this prompt does not redefine them (see TODO-01, TODO-02).
- Skills are versioned, measured, and improved over time (see Skill Improvement Loop).

