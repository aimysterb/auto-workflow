# Index: Master Prompt v2.2, split into files

Source: `prompt-v2_2__1_.md` (2838 lines, 154,781 bytes).
Every line of the source is in exactly one file below, copied verbatim. The only additions are an HTML-comment
header at the top of each file and a `<!-- seg: A-B -->` marker before each copied block. Nothing was rewritten,
reordered within a block, merged or deleted.

## What each agent loads

The master prompt's own *Role loading rule* says each agent reads its role section plus the Autonomy Contract,
Skill Routing, Event Log, Verification Layers, Mandatory Rules and Quality Gates. In files:

| Agent | Always | Role | Phases it is active in |
|---|---|---|---|
| Observer (Layer 0) | `CLAUDE.md`, `core/architecture.md`, `core/autonomy-contract.md`, `core/skill-routing.md`, `core/event-log.md`, `core/verification-layers.md`, `core/mandatory-rules.md`, `core/session-management.md`, `core/skill-improvement-loop.md` | `roles/observer.md` | Phase 0 first, then at checkpoints |
| Architect/Reviewer (Layer 2) | same, minus the Observer-only specification | `roles/architect.md` | 1-6, 8-10, 13-17 |
| Executor (Layer 3) | same | `roles/executor.md` | 3, 6-7, 9 |

Load `reference/multi-agent.md` when running parallel work, and `appendices/A-implementation-backlog.md` when working the backlog.
Section names used in the text (for example "Autonomy Contract") are unchanged; the table below says which file holds each one.

## File map

| File | Original lines | Lines |
|---|---|---|
| `CLAUDE.md` | 1-30, 71-76 | 36 |
| `core/architecture.md` | 31-70, 209-234 | 66 |
| `core/autonomy-contract.md` | 235-302 | 68 |
| `core/skill-routing.md` | 303-330 | 28 |
| `core/event-log.md` | 375-415 | 41 |
| `core/verification-layers.md` | 416-481 | 66 |
| `core/mandatory-rules.md` | 1230-1325 | 96 |
| `core/session-management.md` | 1326-1369, 1432-1478 | 91 |
| `core/skill-improvement-loop.md` | 331-374 | 44 |
| `roles/observer.md` | 77-118, 881-1229, 1609-1629, 1643-1648 | 418 |
| `roles/architect.md` | 119-155, 1649-1654 | 43 |
| `roles/executor.md` | 156-208, 1655-1660 | 59 |
| `phases/0-5-discovery-and-planning.md` | 482-629 | 148 |
| `phases/6-11-implementation-cycle.md` | 630-790 | 161 |
| `phases/12-17-completion.md` | 791-880 | 90 |
| `reference/multi-agent.md` | 1540-1608, 1630-1638 | 78 |
| `reference/file-structure.md` | 1479-1539 | 61 |
| `reference/anti-patterns-and-success.md` | 1370-1431 | 62 |
| `reference/final-instructions-and-intent.md` | 1639-1642, 1661-1704 | 48 |
| `appendices/A-implementation-backlog.md` | 1705-1889 | 185 |
| `appendices/B-rule-check-spec.md` | 1890-1959 | 70 |
| `appendices/C-verify-rules-source.md` | 1960-2675 | 716 |
| `appendices/D-mutation-test-source.md` | 2676-2803 | 128 |
| `appendices/E-revision-notes.md` | 2804-2838 | 35 |

## Using this with Claude Code

- **`CLAUDE.md` is the entry point.** Its routing block (above the first `<!-- seg: -->` marker, so it is not part of the rebuilt prompt)
  imports the seven shared core files with `@` and lists everything else as plain paths to read on demand.
- **HTML comments do not reach the agent.** Claude Code strips block-level HTML comments from `CLAUDE.md` before injecting it,
  so the header comments are notes for human maintainers only. Nothing the agents need lives only in a comment.
  The `<!-- seg: -->` markers are comments too, so they cost no context.
- **Imports organize; they do not save context.** Imported files load in full at launch (about 30 KB for the seven core files).
  Role, phase and reference files are left as plain paths so they load only when read.
- **Superseded wording:** the Document Map text still says "This file is self-contained". The routing block says this no longer
  applies. The text is left verbatim so the rebuild stays byte-identical.
- **Not verified:** whether comments inside *imported* files are also stripped. The headers in the other files are metadata only,
  so nothing depends on it.

## Working with the split

```bash
python3 scripts/check_split.py . /path/to/prompt-v2_2__1_.md   # coverage, markers, byte-for-byte round-trip
python3 scripts/build_prompt.py . PROMPT.full.md                # rebuild the single-file prompt
python3 scripts/verify_rules.py PROMPT.full.md                  # Layer 2 rule check on the rebuilt file
python3 scripts/mutation_rules.py PROMPT.full.md                # confirms the checker catches defects
```

- **Editing:** change text inside a segment freely and keep the `<!-- seg: ... -->` lines. After any change, rebuild and run
  `check:rules`, as the prompt requires. `check_split.py` check 3 will then report a difference from the original; that is expected.
- **Single-file reference:** `PROMPT.full.md` is generated. Edit the parts, not the generated file.
- **`scripts/verify_rules.py` and `scripts/mutation_rules.py`** were extracted from Appendices C and D with the prompt's own snippet.
  The appendices stay the source of truth: re-extract after changing them. The checker expects the whole prompt as one file,
  which is why the rebuild step comes first.
- **Section numbers and IDs** (Phase 0-17, TODO-nn, AD-n, Tier 1-3, Class A-C) are untouched.
- This is the mechanical split. It is not TODO-13's deliverable (an orchestrator of at most 80 lines plus role skills),
  which depends on TODO-04 to TODO-22. The parts here are the input for that work.
