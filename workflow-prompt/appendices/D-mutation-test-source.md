<!--
FILE:       appendices/D-mutation-test-source.md
PURPOSE:    Appendix D: source of scripts/mutation_rules.py.
LOADED BY:  Tooling; extract, do not read.
SOURCE:     Master Prompt v2.2, original lines 2676-2803, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 2676-2803 -->
---

## Appendix D: Source of `scripts/mutation_rules.py` (mutation test for `check:rules`)

Run: `python3 scripts/mutation_rules.py <path of the file containing this prompt>`. Exit code 0 means every injected defect was caught. Run it after any change to the rule check or to the structure of this prompt.

```python
# FILE: scripts/mutation_rules.py
"""
Mutation test for check:rules (this file is Appendix D of the prompt).

Usage:  python3 scripts/mutation_rules.py PROMPT.md [--verifier scripts/verify_rules.py]

Each mutation injects ONE defect into a temporary copy of the prompt. The rule checker must FAIL on the
expected check ID. A mutation it misses means the checker has a blind spot. Exit 0 only if all are caught.
"""
import argparse, os, re, subprocess, sys, tempfile

ap = argparse.ArgumentParser()
ap.add_argument("prompt")
ap.add_argument("--verifier", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_rules.py"))
args = ap.parse_args()
FENCE = "`" * 3
original = open(args.prompt, encoding="utf-8").read()


def section(text, start_pat, end_pat):
    """Return (start, end) character offsets of the text between two heading patterns."""
    a = re.search(start_pat, text, re.M)
    b = re.search(end_pat, text, re.M)
    return a.start(), b.start()


def whole(fn):
    return fn


def in_main(fn):
    def run(text):
        a, _ = section(text, r"^## Appendix A", r"^## Appendix B")
        return fn(text[:a]) + text[a:]
    return run


def in_appendix_a(fn):
    def run(text):
        a, b = section(text, r"^## Appendix A", r"^## Appendix B")
        return text[:a] + fn(text[a:b]) + text[b:]
    return run


def in_appendix_c(fn):
    def run(text):
        a, b = section(text, r"^## Appendix C", r"^## Appendix D")
        return text[:a] + fn(text[a:b]) + text[b:]
    return run


def cut_line(needle):
    def f(s):
        keep = [l for l in s.split("\n") if needle not in l]
        assert len(keep) < len(s.split("\n")), needle
        return "\n".join(keep)
    return f


def rep(old, new, count=1):
    def f(s):
        assert old in s, old
        return s.replace(old, new, count)
    return f


MUTATIONS = [
    ("fan-out review cites the wrong phase", "B3", in_main(rep("assigned portion (Phase 8)", "assigned portion (Phase 7)"))),
    ("spec approval gate removed from Phase 2", "B4", in_main(cut_line("approves the specification (requirements"))),
    ("an event loses its producer row", "B7b", in_main(cut_line("| `agent_conflict` |"))),
    ("an undeclared event is emitted", "B7", in_main(rep("emit an `escalation` event", "emit an `escalation_v2` event"))),
    ("Executor activation loses Phases 10-11", "B5", in_main(cut_line("- Phases 10-11: Fixes after debugging"))),
    ("meta-review cadence drifts from expiry window", "B11b", in_main(rep("Every 5 sessions - meta-review", "Every 7 sessions - meta-review"))),
    ("stuck threshold differs from the backlog", "B11", in_main(rep("The same failure occurs 3 times", "The same failure occurs 4 times"))),
    ("Observer permissions definition removed", "B10", in_main(rep("**Observer write permissions** (part of the Immutable Core):", "**Observer notes:**"))),
    ("Phase 10 cap marker removed", "B10", in_main(rep("**Cap (Immutable Core):**", "**Cap:**"))),
    ("a Class D appears", "B6", in_main(rep("| C | Anything touching", "| D | Experimental | None |\n| C | Anything touching"))),
    ("prompt cites a skill that does not exist", "B8", in_main(rep("(`wf-wrap`)", "(`wf-launch`)"))),
    ("prompt names a file missing from the tree", "B9", in_main(rep("`docs/MULTI_AGENT_GUIDE.md` is an optional", "`docs/SWARM_GUIDE.md` is an optional"))),
    ("phase heading duplicated", "B1", in_main(rep("#### Phase 12: Repeat Until MVP Completion", "#### Phase 11: Repeat Until MVP Completion"))),
    ("backlog dependency cycle (01 <-> 02)", "B13c",
     in_appendix_a(rep("### TODO-01: Audit existing skills against v2.2\n- **Priority:** P0 | **Depends on:** none",
                       "### TODO-01: Audit existing skills against v2.2\n- **Priority:** P0 | **Depends on:** 02"))),
    ("backlog task depends on a later wave", "B13e",
     in_appendix_a(rep("### TODO-03: Event-log hooks and schema validator\n- **Priority:** P0 | **Depends on:** 02",
                       "### TODO-03: Event-log hooks and schema validator\n- **Priority:** P0 | **Depends on:** 13"))),
    ("an audit rule row is deleted (AD-7)", "B14", in_main(cut_line("| AD-7 |"))),
    ("AD-6 phase list drifts from the touchpoints", "B14c", in_main(rep("outside Phases 1, 2, 3, 4, 13, 16", "outside Phases 1, 2, 3, 13, 16"))),
    ("Critical-rule list in the text omits AD-13", "B14e", in_main(rep("(AD-5, AD-6, AD-7, AD-10, AD-13)", "(AD-5, AD-6, AD-7, AD-10)"))),
    ("an audit rule mentions an undeclared event", "B14b", in_main(rep("A `user_question` occurs outside", "A `user_inquiry` occurs outside"))),
    ("Verification Layers section loses its heading", "B10", in_main(rep("## Verification Layers (v2.2)", "## Verification Layer (v2.2)"))),
    ("skill trigger default drifts from the backlog", "B15b", in_main(rep("Success rate below 80%", "Success rate below 70%"))),
    ("skill Class C row relabelled", "B15", in_main(rep(" | C | User approval |", " | B | User approval |"))),
    ("enforcement ladder gains a fourth level", "B14f",
     in_main(rep("(where the platform supports it) |", "(where the platform supports it) |\n| 3 - Quarantine | The skill is disabled |"))),
    ("backlog stops covering AD-13", "B14d", in_appendix_a(rep("AD-13", "AD-XX", 99))),
    ("bootstrap rule removed", "B14h", in_main(rep("**Bootstrap rule:**", "**Note:**"))),
    ("prompt names an undefined check verb", "B16", in_main(rep("`check:audit` (Layer 3)", "`check:lint` (Layer 3)"))),
    ("embedded verifier no longer compiles", "A2", in_appendix_c(rep("def check(cid, desc, ok, detail=\"\"):", "def check((cid, desc, ok, detail=\"\"):"))),
    ("embedded file tag removed", "A1", in_appendix_c(rep("# FILE: scripts/verify_rules.py", "# file: scripts/verify_rules.py"))),
    ("an appendix is missing", "A3", whole(lambda s: s.replace("## Appendix E:", "## Notes E:"))),
]

failures = 0
for desc, expect_id, mutate in MUTATIONS:
    text = mutate(original)
    assert text != original, "mutation did not change the prompt: " + desc
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(text)
        path = f.name
    r = subprocess.run([sys.executable, args.verifier, path], capture_output=True, text=True)
    os.unlink(path)
    failed = set(re.findall(r"^FAIL (\S+)", r.stdout, re.M))
    caught = expect_id in failed
    failures += not caught
    print("%s  %-50s expect %-5s got %s" % ("CAUGHT" if caught else "MISSED", desc, expect_id, sorted(failed) or "nothing"))

print("\n%d/%d mutations caught" % (len(MUTATIONS) - failures, len(MUTATIONS)))
sys.exit(1 if failures else 0)
```

