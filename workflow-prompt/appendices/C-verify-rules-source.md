<!--
FILE:       appendices/C-verify-rules-source.md
PURPOSE:    Appendix C: source of scripts/verify_rules.py (Layer 2 rule check) with extraction snippet.
LOADED BY:  Tooling; extract, do not read.
SOURCE:     Master Prompt v2.2, original lines 1960-2675, copied verbatim.
PRECEDENCE: Unchanged from the master prompt: Autonomy Contract, Event Log, Skill Routing,
            Verification Layers and Immutable Core win over any conflicting text elsewhere.
ADDED BY SPLIT: this comment block and the '<!-- seg: A-B -->' markers only. All other text is verbatim.
-->

<!-- seg: 1960-2675 -->
---

## Appendix C: Source of `scripts/verify_rules.py` (Layer 2 rule check)

Run: `python3 scripts/verify_rules.py <path of the file containing this prompt>`. Exit code 0 means every check passed. What it checks is described in Appendix B.

To extract both scripts from this file into the repository (TODO-00):

```bash
python3 - PROMPT.md <<'EOF'
import re, sys, pathlib
F = chr(96) * 3
text = open(sys.argv[1], encoding="utf-8").read()
for name, code in re.findall(F + r"python\n# FILE: (\S+)\n(.*?)\n" + F, text, re.S):
    p = pathlib.Path(name); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code + "\n", encoding="utf-8"); print("wrote", name)
EOF
```

```python
# FILE: scripts/verify_rules.py
"""
check:rules - Layer 2 verification of the master prompt (this file is Appendix C of the prompt).

Usage:  python3 scripts/verify_rules.py PROMPT.md

Part A  Embedded code   the prompt's appendices contain compilable copies of this script and the mutation test
Part B  Consistency     static checks over the prompt text; the main prompt is everything before Appendix A,
                        and Appendix A (the backlog) is checked against it
Part C  Model checking  exhaustive exploration of finite models of the rules (six models)

Exit code 0 only if every check passes. Warnings never fail the run.
"""
import argparse, os, re, sys

sys.setrecursionlimit(10000)
ap = argparse.ArgumentParser()
ap.add_argument("prompt", help="path of the file that contains the master prompt")
args = ap.parse_args()

# Skills that exist today (from the user's list) plus the two the TODO creates.
EXISTING_SKILLS = """architecture-review ci-pipeline constraints domain-modeling executing-plans
experience-evolution exploration finish-branch performance planning-with-files review-gate
security-hardening session-end source-driven spec stack-selection systematic-debugging tdd ui-design
verification-before-completion wf wf-bootstrap wf-debug wf-explore wf-review wf-ship wf-stack wf-wrap""".split()
NEW_SKILLS = ["wf-run", "wf-feedback"]
ALL_SKILLS = set(EXISTING_SKILLS) | set(NEW_SKILLS)

results = []  # (id, status, description, detail)


def check(cid, desc, ok, detail=""):
    results.append((cid, "PASS" if ok else "FAIL", desc, detail))


def warn(cid, desc, detail=""):
    results.append((cid, "WARN", desc, detail))


def read(p):
    return open(p, encoding="utf-8").read()


FENCE = "`" * 3
v22 = read(args.prompt)
_mA = re.search(r"^## Appendix A", v22, re.M)
_mB = re.search(r"^## Appendix B", v22, re.M)
main = v22[:_mA.start()] if _mA else v22
appendix_a = v22[_mA.start():_mB.start()] if (_mA and _mB) else ""
L = main.split("\n")

# ============================================================== PART A
def _part_A():
    blocks = re.findall(FENCE + r"python\n# FILE: (\S+)\n(.*?)\n" + FENCE, v22, re.S)
    names = sorted(b[0] for b in blocks)
    check("A1", "Appendices C and D each embed one tagged Python file (verify_rules.py and mutation_rules.py)",
          names == ["scripts/mutation_rules.py", "scripts/verify_rules.py"], str(names))
    bad = []
    for name, code in blocks:
        try:
            compile(code, name, "exec")
        except SyntaxError as e:
            bad.append("%s: %s" % (name, e))
    check("A2", "The embedded Python files compile", bool(blocks) and not bad, str(bad))
    check("A3", "Appendices A-E are all present, in order",
          [m for m in re.findall(r"^## Appendix ([A-E])\b", v22, re.M)] == list("ABCDE"))


# ============================================================== PART B
def _part_B():
    body = main
    check("B0", "Appendix A (the backlog) is present and follows the main prompt", bool(appendix_a))

    # B1 phase headings
    heads = {}
    for k, l in enumerate(L):
        m = re.match(r"^#{3,4} Phase (\d+):", l)
        if m:
            heads.setdefault(int(m.group(1)), []).append(k)
    ok = sorted(heads) == list(range(0, 18)) and all(len(v) == 1 for v in heads.values()) \
        and [heads[n][0] for n in range(18)] == sorted(heads[n][0] for n in range(18))
    check("B1", "Phases 0-17 each appear exactly once, in ascending order", ok)
    title = {n: L[heads[n][0]] for n in heads}


    def block(n):
        a = heads[n][0]
        b = heads[n + 1][0] if n + 1 in heads else len(L)
        return "\n".join(L[a:b])


    # B2 every phase number referenced exists
    refs = [int(x) for m in re.finditer(r"Phases? (\d+)(?:-(\d+))?", body) for x in m.groups() if x]
    check("B2", "Every 'Phase N' / 'Phases N-M' reference names a real phase (0-17)",
          all(0 <= r <= 17 for r in refs), str(sorted(set(refs))))

    # B3 semantic phase references
    sem = [
        (r"Implementation\*\* - Write code according to plans \(Phase (\d+)\)", ["Execution"]),
        (r"Bug Fixes\*\* - Address review findings \(Phase (\d+)\)", ["Fix"]),
        (r"Review\*\* - Independently review completed work \(Phase (\d+)\)", ["Review"]),
        (r"Each reviewer examines assigned portion \(Phase (\d+)\)", ["Review"]),
        (r"Executors work in parallel \(Phase (\d+)\)", ["Execution"]),
        (r"MVP review \(Phase (\d+)\)", ["MVP Review"]),
        (r"Release GO/NO-GO \(Phase (\d+)\)", ["Release"]),
        (r"Prototype journey approval \(Phase (\d+)\)", ["Prototype"]),
        (r"MVP scope approval \(Phase (\d+)\)", ["MVP Definition"]),
        (r"Planning\*\* - Create roadmaps, tickets, and execution plans \(Phases (\d+)-(\d+)\)", ["Planning", "Planning"]),
    ]
    miss = []
    for pat, kws in sem:
        m = re.search(pat, body)
        if not m:
            miss.append(("reference missing", pat))
            continue
        for g, kw in zip(m.groups(), kws):
            if kw not in title[int(g)]:
                miss.append((pat, int(g), title[int(g)]))
    check("B3", "Each cross-reference points at a phase whose title matches what the reference claims", not miss, str(miss))

    # B4 touchpoints vs approval gates
    tp = body.split("### Human Touchpoints")[1].split("Anything not on this list")[0]
    tp_phases = set()
    for m in re.finditer(r"Phases? (\d+)(?:-(\d+))?", tp):
        a = int(m.group(1)); b = int(m.group(2) or a)
        tp_phases.update(range(a, b + 1))
    yes = {n for n in heads if "User Approval Required:** YES" in block(n)}
    check("B4", "Phases requiring user approval == {2,3,4,13,16}, all of them listed as touchpoints",
          yes == {2, 3, 4, 13, 16} and yes <= tp_phases, "approval phases=%s touchpoint phases=%s" % (sorted(yes), sorted(tp_phases)))
    check("B4b", "Only non-approval touchpoint phase is Phase 1 (the batched intake interview)",
          tp_phases - yes == {1}, str(sorted(tp_phases - yes)))

    # B5 agent <-> activation coverage
    act_idx = [k for k, l in enumerate(L) if l.startswith("**When You Activate:**")]
    assert len(act_idx) == 3, act_idx


    def act_set(k):
        s = set()
        for l in L[k + 1:]:
            if not l.strip():
                break
            m = re.match(r"- Phases? (\d+)(?:-(\d+))?", l)
            if m:
                a = int(m.group(1)); b = int(m.group(2) or a)
                s.update(range(a, b + 1))
        return s


    layer_act = {2: act_set(act_idx[1]), 3: act_set(act_idx[2])}
    obs_block = "\n".join(L[act_idx[0]:act_idx[0] + 9])
    layer_act[0] = {0} | ({11} if "ticket close" in obs_block else set())
    gaps = []
    for n in range(18):
        m = re.search(r"\*\*Agents?:\*\*(.*)", block(n))
        if not m:
            continue
        line = m.group(1)
        layers = set()
        if "Observer" in line: layers.add(0)
        if "Architect" in line or "Reviewer" in line: layers.add(2)
        if "Executor" in line: layers.add(3)
        for ly in layers:
            if n not in layer_act[ly]:
                gaps.append((n, "Layer %d not in its activation list" % ly))
    check("B5", "Every layer named as the agent of a phase has that phase in its own activation list", not gaps, str(gaps))
    box = re.search(r"│ Activation: Phases ([\d, -]+)\s*│", body)
    box_set = set()
    for part in box.group(1).split(","):
        a, _, b = part.strip().partition("-")
        box_set.update(range(int(a), int(b or a) + 1))
    check("B5b", "Architect activation list is contained in the layer diagram's activation line",
          layer_act[2] <= box_set, "diagram=%s architect=%s" % (sorted(box_set), sorted(layer_act[2])))

    # B6 tier / class vocabulary
    tiers = set(re.findall(r"\bTier (\d)", body))
    classes = set(re.findall(r"\bClass ([A-Z])\b", body))
    tier_sec = body.split("### Decision Tiers")[1].split("### Decision Queue")[0]
    class_sec = body.split("**Improvement Classes:**")[1].split("### Learning Loops")[0]
    class_rows = set(re.findall(r"^\| ([A-Z]) \|", class_sec, re.M))
    tier_rows = set(re.findall(r"^\| (\d) - ", tier_sec, re.M))
    check("B6", "Only Tiers 1-3 and Classes A-C are referenced or defined (text and table rows), and each is defined",
          tiers <= {"1", "2", "3"} and classes <= {"A", "B", "C"} and class_rows == {"A", "B", "C"} and tier_rows == {"1", "2", "3"},
          "tiers=%s classes=%s class_rows=%s tier_rows=%s" % (sorted(tiers), sorted(classes), sorted(class_rows), sorted(tier_rows)))

    # B7 events
    decl_line = next(l for l in L if l.startswith("**Event types:**"))
    declared = set(re.findall(r"`([a-z_]+)`", decl_line))
    prod_rows = [l for l in L if re.match(r"^\| `[a-z_]+`", l)]
    produced = set()
    for r in prod_rows:
        produced.update(re.findall(r"`([a-z_]+)`", r.split("|")[1]))
    emit_refs = set(re.findall(r"[Ee]mit(?:s)? (?:an? )?`([a-z0-9_]+)`", body)) \
        | set(re.findall(r"`([a-z0-9_]+)` events?", body)) | set(re.findall(r"Emit ([a-z]+_[a-z0-9_]+)\b", body))
    emit_refs -= {"events"}
    check("B7", "Every event referenced in rules is a declared event type", emit_refs <= declared, str(sorted(emit_refs - declared)))
    check("B7b", "Every declared event type has a producer row (who emits it, and when)", declared == produced and declared,
          "no producer: %s; undeclared producers: %s" % (sorted(declared - produced), sorted(produced - declared)))

    # B8 skills
    tokens = set(re.findall(r"`([a-z]+(?:-[a-z]+)+)`", body))
    unknown = sorted(t for t in tokens if t not in ALL_SKILLS)
    check("B8", "Every hyphenated backticked name is a real skill (or one of the two NEW skills)", not unknown, str(unknown))
    route = body.split("## Skill Routing (v2.2)")[1].split("## Event Log")[0]
    unused = sorted(s for s in EXISTING_SKILLS if f"`{s}`" not in route and f"`{s}`" not in body)
    if unused:
        warn("B8b", "Existing skills never referenced by the prompt", str(unused))

    # B9 files
    tree_start = L.index("project/")
    tree_end = next(k for k in range(tree_start, len(L)) if L[k].startswith(FENCE))
    tree = "\n".join(L[tree_start:tree_end])
    tree_names = set(re.findall(r"([A-Za-z0-9_.-]+\.md)", tree))
    file_refs = {os.path.basename(x) for x in re.findall(r"`([A-Za-z0-9_./-]+\.md)`", body)}
    missing = sorted(f for f in file_refs if f not in tree_names)
    check("B9", "Every .md file the prompt names appears in the File Structure Reference", not missing, str(missing))

    # B10 immutable core has a definition for each item
    core_needs = {
        "touchpoint list": "### Human Touchpoints" in body,
        "tier definitions": "### Decision Tiers" in body,
        "Safety Rules": "### Safety Rules" in body,
        "Quality Gates": re.search(r"^#+ .*Quality Gates", body, re.M) is not None,
        "Phase 10 cap": "**Cap (Immutable Core):**" in body,
        "Observer write permissions": "**Observer write permissions**" in body,
        "verification layers": "## Verification Layers (v2.2)" in body,
    }
    check("B10", "Every Immutable Core item is defined somewhere in the prompt (no dangling references)",
          all(core_needs.values()), str([k for k, v in core_needs.items() if not v]))
    classC = re.search(r"^\| C \|(.*)$", body, re.M).group(1).lower()
    core_par = re.search(r"No agent, including the Observer.*", body).group(0).lower()
    pairs = [("touchpoint", "touchpoint"), ("tier", "tier"), ("safety", "safety"), ("quality gates", "quality gates"),
             ("review cap", "review/fix cap"), ("observer permissions", "observer write permissions"),
             ("verification layers", "verification layers")]
    bad = [a for a, b in pairs if a not in classC or b not in core_par]
    check("B10b", "Class C scope and the Immutable Core list name the same seven items", not bad, str(bad))

    # B11 numeric constants agree between prompt and TODO
    todo = appendix_a
    P = lambda pat, txt=body: re.search(pat, txt).group(1)
    const_prompt = dict(
        same_fail=P(r"same failure occurs (\d+) times"), est=P(r"exceeds (\d+)x"), steps=P(r"(\d+) consecutive steps"),
        meta=P(r"Every (\d+) sessions"), promo=P(r"at least (\d+) independent"), expiry=P(r"within (\d+) sessions"),
        rollup=P(r"older than (\d+) sessions"))
    t = re.search(r"stuck rule (\d+) failures / (\d+)x estimate / (\d+) steps", todo)
    const_todo = dict(same_fail=t.group(1), est=t.group(2), steps=t.group(3),
                      meta=P(r"meta-review every (\d+) sessions", todo), promo=P(r"promotion at (\d+) evidence", todo),
                      expiry=P(r"expiry after (\d+) sessions", todo))
    diff = {k: (const_prompt[k], const_todo[k]) for k in const_todo if const_prompt[k] != const_todo[k]}
    check("B11", "Default thresholds (stuck rule, meta-review cadence, promotion, expiry) match between prompt and TODO",
          not diff, str(diff))
    check("B11b", "Meta-review cadence, expiry window, and event-rollup window are all the same number of sessions",
          len({const_prompt["meta"], const_prompt["expiry"], const_prompt["rollup"]}) == 1, str(const_prompt))

    # B12 the review cap is stated identically everywhere and old loops are gone
    caps = len(re.findall(r"1 review pass, 1 fix pass, 1 debug-and-reverify", body))
    stale = [s for s in ["Repeat Phases 7-8", "Maximum 3 review", "Always runs in background", "Engagement score",
                         "Load all learning files", "Gets user approval for parallel"] if s in body]
    check("B12", "Review cap stated in Phase 10, anti-patterns, and the change summary; no v2.1 loop wording remains",
          caps >= 2 and not stale, "cap mentions=%d stale=%s" % (caps, stale))

    # B13 TODO graph
    tasks = {}
    for m in re.finditer(r"### TODO-(\d+):.*?\n- \*\*Priority:\*\* (P\d) \| \*\*Depends on:\*\* ([^|]*?) \|", todo, re.S):
        d = [x for x in re.findall(r"\d+", m.group(3))]
        tasks[m.group(1)] = d
    ids = set(tasks)
    refd = set(re.findall(r"TODO-(\d+)", body))
    check("B13", "Every TODO-NN cited in the prompt exists in the TODO file", refd <= ids, "missing: %s" % sorted(refd - ids))
    check("B13b", "All dependencies in the TODO file name real tasks", all(set(d) <= ids for d in tasks.values()))
    # acyclic via Kahn
    indeg = {k: len(v) for k, v in tasks.items()}
    q = [k for k, v in indeg.items() if v == 0]
    order = []
    while q:
        n = q.pop(); order.append(n)
        for k, v in tasks.items():
            if n in v:
                indeg[k] -= 1
                if indeg[k] == 0:
                    q.append(k)
    check("B13c", "TODO dependency graph is acyclic (a valid execution order exists)", len(order) == len(tasks))
    wave = {}
    for m in re.finditer(r"\| ([A-E]): [^|]*\| ([^|]*)\|", todo):
        for x in re.findall(r"\d\d", m.group(2)):
            wave[x] = m.group(1)
    check("B13d", "Every task is in exactly one wave", set(wave) == ids and len(wave) == len(ids))
    viol = [(k, d) for k, ds in tasks.items() for d in ds if wave[d] > wave[k]]
    check("B13e", "No task depends on a task in a later wave", not viol, str(viol))




    # B14 Layer 3 audit rules
    ver = body.split("## Verification Layers (v2.2)")[1].split("## Phase 0 and the 17-Phase")[0]
    audit_rows = re.findall(r"^\| (AD-\d+) \| (\w+) \| (Critical|Warn) \| (.*) \|$", ver, re.M)
    ad_ids = [r[0] for r in audit_rows]
    check("B14", "Audit rules AD-1..AD-n are consecutive and unique, each with a scope and a severity",
          ad_ids == ["AD-%d" % k for k in range(1, len(ad_ids) + 1)] and len(ad_ids) >= 10, str(ad_ids))
    FIELD_NAMES = {"ref", "items", "check", "outcome", "skill", "tier", "phase"}
    unknown_ev = sorted({t for r in audit_rows for t in re.findall(r"`([a-z_]+)`", r[3])} - declared - FIELD_NAMES)
    check("B14b", "Every event or field an audit rule mentions is declared in the Event Log", not unknown_ev, str(unknown_ev))
    ad6 = next((r for r in audit_rows if r[0] == "AD-6"), None)
    ad6_phases = set(int(x) for x in re.findall(r"\d+", re.search(r"outside Phases ([\d, ]+)", ad6[3]).group(1))) if ad6 else set()
    check("B14c", "AD-6 (no unplanned interruption) lists exactly the touchpoint phases", ad6_phases == tp_phases,
          "AD-6=%s touchpoints=%s" % (sorted(ad6_phases), sorted(tp_phases)))
    check("B14d", "Every audit rule ID appears in the TODO that implements it", all(i in todo for i in ad_ids),
          str([i for i in ad_ids if i not in todo]))
    crit_table = {r[0] for r in audit_rows if r[2] == "Critical"}
    crit_text = set(re.findall(r"AD-\d+", re.search(r"The Critical rules \(([^)]*)\)", ver).group(1)))
    check("B14e", "The list of Critical rules in the text equals the Critical rows in the table", crit_table == crit_text,
          "table=%s text=%s" % (sorted(crit_table), sorted(crit_text)))
    lvl_rows = set(re.findall(r"^\| (\d) - ", ver.split("### Enforcement ladder")[1], re.M))
    check("B14f", "The enforcement ladder defines levels 0, 1, 2 and no others", lvl_rows == {"0", "1", "2"}, str(sorted(lvl_rows)))
    models_claimed = ["ticket lifecycle", "driver loop", "improvement lifecycle", "skill-change lifecycle",
                      "enforcement ladder", "rule-check gate"]
    check("B14h", "Verification Layers defines a bootstrap rule for verbs not yet defined in CONSTRAINTS.md",
          "**Bootstrap rule:**" in ver and "MISSING" in ver)
    check("B14g", "Layer 2 names the six finite-state models that Part C of the verifier actually checks",
          all(m in ver for m in models_claimed))

    verbs = set(re.findall(r"check:([a-z]+)", body))
    check("B16", "Every check: verb the prompt names is one of the six defined verbs",
          verbs <= {"fast", "task", "full", "rules", "audit", "skills"}, str(sorted(verbs)))

    # B15 Skill Improvement Loop
    skill_sec = body.split("## Skill Improvement Loop (v2.2)")[1].split("## Event Log (v2.2)")[0]
    sk_classes = set(re.findall(r"^\| .* \| ([ABC]) \| .* \|$", skill_sec, re.M))
    check("B15", "Skill change classes A, B, and C are each defined with a gate", sk_classes == {"A", "B", "C"}, str(sorted(sk_classes)))
    m1 = re.search(r"(\d+) attributable user corrections within (\d+) sessions", skill_sec)
    prompt_sk = (P(r"Success rate below (\d+)%", skill_sec), P(r"Retries per use above ([\d.]+)", skill_sec),
                 m1.group(1), m1.group(2), P(r"unused for (\d+) sessions", skill_sec))
    m2 = re.search(r"skill triggers (\d+)% / ([\d.]+) / (\d+) corrections in (\d+) sessions / (\d+) sessions unused", todo)
    check("B15b", "Skill-improvement trigger defaults match between prompt and TODO", m2 is not None and prompt_sk == m2.groups(),
          "prompt=%s todo=%s" % (prompt_sk, m2.groups() if m2 else None))
    check("B15c", "Skill changes are gated by check:skills and recorded in SKILL_LEDGER.md in the rules that govern them",
          "check:skills" in skill_sec and "SKILL_LEDGER.md" in skill_sec and "`check:skills`" in body.split("### Immutable Core")[1].split("---")[0])

# ============================================================== PART C
def _part_C():
    def explore(init, succ):
        seen, edges, stack = {init}, {}, [init]
        while stack:
            s = stack.pop()
            edges[s] = succ(s)
            for _, n in edges[s]:
                if n not in seen:
                    seen.add(n); stack.append(n)
        return seen, edges


    def find_cycle(edges):
        WHITE, GREY, BLACK = 0, 1, 2
        color = {s: WHITE for s in edges}

        def dfs(s):
            color[s] = GREY
            for _, n in edges[s]:
                if color[n] == GREY:
                    return True
                if color[n] == WHITE and dfs(n):
                    return True
            color[s] = BLACK
            return False
        return any(color[s] == WHITE and dfs(s) for s in list(edges))


    def longest(edges, init):
        memo = {}

        def f(s):
            if s in memo:
                return memo[s]
            memo[s] = 0 if not edges[s] else 1 + max(f(n) for _, n in edges[s])
            return memo[s]
        return f(init)


    # ---- C1 ticket lifecycle (Phases 7-11 with the Phase 10 cap and the stuck rule)
    def ticket_model(stuck=3, cap_dbg=1, loop_back=False):
        def succ(s):
            stage, f, rev, fix, dbg, vpass, q = s
            o = []
            if stage == "EXEC":
                o.append(("exec_ok", ("REVIEW", f, rev, fix, dbg, vpass, q)))
                if f + 1 >= stuck:
                    o.append(("stuck", ("BLOCKED", f + 1, rev, fix, dbg, vpass, True)))
                else:
                    o.append(("exec_fail", ("EXEC", f + 1, rev, fix, dbg, vpass, q)))
            elif stage == "REVIEW":
                inc = 0 if loop_back else 1  # uncapped mutant does not track counters (keeps state space finite)
                o.append(("review_clean", ("VERIFY", f, rev + inc, fix, dbg, vpass, q)))
                o.append(("review_findings", ("FIX", f, rev + inc, fix, dbg, vpass, q)))
            elif stage == "FIX":
                nxt = "REVIEW" if loop_back else "VERIFY"
                o.append(("fix_done", (nxt, f, rev, fix + (0 if loop_back else 1), dbg, vpass, q)))
            elif stage == "VERIFY":
                o.append(("verify_pass", ("DONE", f, rev, fix, dbg, True, q)))
                if dbg < cap_dbg:
                    o.append(("verify_fail", ("DEBUG", f, rev, fix, dbg + 1, False, q)))
                else:
                    o.append(("verify_fail_capped", ("BLOCKED", f, rev, fix, dbg, False, True)))
            elif stage == "DEBUG":
                o.append(("debug_done", ("VERIFY", f, rev, fix, dbg, False, q)))
            return o
        return succ


    init1 = ("EXEC", 0, 0, 0, 0, False, False)
    seen1, edges1 = explore(init1, ticket_model())
    terminal1 = {s for s in seen1 if not edges1[s]}
    check("C1a", "Ticket lifecycle: state graph is acyclic, so every ticket run terminates [%d states]" % len(seen1),
          not find_cycle(edges1))
    check("C1b", "Ticket lifecycle: every terminal state is DONE or BLOCKED (no dead ends)",
          all(s[0] in ("DONE", "BLOCKED") for s in terminal1))
    check("C1c", "Ticket lifecycle: counters never exceed the cap (review<=1, fix<=1, debug<=1) in any reachable state",
          all(s[2] <= 1 and s[3] <= 1 and s[4] <= 1 for s in seen1))
    check("C1d", "Ticket lifecycle: DONE is reachable only after a passing verification",
          all(s[5] for s in seen1 if s[0] == "DONE"))
    check("C1e", "Ticket lifecycle: BLOCKED always carries a queue entry (nothing is dropped silently)",
          all(s[6] for s in seen1 if s[0] == "BLOCKED"))
    check("C1f", "Ticket lifecycle: both outcomes are reachable (DONE and BLOCKED), so the properties are not vacuous",
          {s[0] for s in terminal1} == {"DONE", "BLOCKED"})
    LP = longest(edges1, init1)
    check("C1g", "Ticket lifecycle: longest run is bounded (%d transitions with stuck=3, cap=1/1/1)" % LP, LP < 100)
    # non-vacuity: the v2.1-style 'loop until clean' rule must be caught as a cycle
    seen_m, edges_m = explore(init1, ticket_model(loop_back=True))
    check("C1h", "Non-vacuity: removing the cap (fix -> review loop) IS detected as a cycle by the same checker",
          find_cycle(edges_m))

    # ---- C2 driver over tickets with dependencies and a decision queue
    DEPS = {"T1": [], "T2": ["T1"], "T3": ["T1"], "T4": ["T2", "T3"], "T5": []}
    NAMES = sorted(DEPS)


    def driver_succ(s):
        st = dict(zip(NAMES, s[:-1])); mode = s[-1]
        if mode != "RUN":
            return []
        ready = [t for t in NAMES if st[t] == "PENDING" and all(st[d] == "DONE" for d in DEPS[t])]
        if not ready:
            done = all(v == "DONE" for v in st.values())
            return [("touchpoint", tuple(st[t] for t in NAMES) + ("COMPLETE" if done else "HANDOFF",))]
        o = []
        for t in ready:
            for res in ("DONE", "BLOCKED", "WAITING"):  # WAITING = Tier 3 decision queued
                n = dict(st); n[t] = res
                o.append(("run_" + t + "_" + res, tuple(n[x] for x in NAMES) + ("RUN",)))
        return o


    init2 = tuple("PENDING" for _ in NAMES) + ("RUN",)
    seen2, edges2 = explore(init2, driver_succ)
    check("C2a", "Driver loop: state graph is acyclic, so an autonomous stretch always ends [%d states]" % len(seen2),
          not find_cycle(edges2))
    final2 = {s for s in seen2 if s[-1] != "RUN"}
    check("C2b", "Driver loop: no deadlock; every run ends at a human touchpoint (COMPLETE or HANDOFF)",
          all(s[-1] != "RUN" or edges2[s] for s in seen2) and {s[-1] for s in final2} == {"COMPLETE", "HANDOFF"})
    def _ready(s):
        st = dict(zip(NAMES, s[:-1]))
        return [t for t in NAMES if st[t] == "PENDING" and all(st[d] == "DONE" for d in DEPS[t])]


    _c2c = True
    for s in seen2:
        for lbl, n in edges2[s]:
            if lbl == "touchpoint":
                _c2c &= (n[-1] != "RUN") and not _ready(s)   # user contacted only when no work is ready
            else:
                _c2c &= lbl.startswith("run_")               # every other transition is autonomous work
    check("C2c", "Driver loop: the user is contacted only when no ready work remains (no unplanned interruption on any path)", _c2c)
    check("C2d", "Driver loop: a ticket is never DONE unless all its dependencies are DONE",
          all(dict(zip(NAMES, s[:-1]))[t] != "DONE" or all(dict(zip(NAMES, s[:-1]))[d] == "DONE" for d in DEPS[t])
              for s in seen2 for t in NAMES))


    def root_cause(st, t, seen=None):
        if st[t] in ("BLOCKED", "WAITING"):
            return True
        return st[t] == "PENDING" and any(st[d] != "DONE" and root_cause(st, d) for d in DEPS[t])


    check("C2e", "Driver loop: at every HANDOFF, each unfinished ticket traces to a queued root cause the handoff can report",
          all(root_cause(dict(zip(NAMES, s[:-1])), t) for s in final2 if s[-1] == "HANDOFF"
              for t in NAMES if dict(zip(NAMES, s[:-1]))[t] != "DONE"))
    check("C2f", "Driver loop: independent work continues past a blocked ticket (T5 can finish while T1 is BLOCKED)",
          any(dict(zip(NAMES, s[:-1]))["T1"] == "BLOCKED" and dict(zip(NAMES, s[:-1]))["T5"] == "DONE" for s in seen2))
    check("C2g", "Driver loop: a ticket parked on a Tier 3 decision (WAITING) is never executed afterwards",
          not any(lbl.startswith("run_") and dict(zip(NAMES, s[:-1]))[lbl.split("_")[1]] == "WAITING"
                  for s in seen2 for lbl, _ in edges2[s]))


    # ---- C3 improvement lifecycle (Classes A/B/C)
    def impr_model(cls, ext_cap=1, observer_may_apply_C=False):
        def succ(s):
            status, approved, ledger, ext = s
            o = []
            if status == "PROPOSED":
                if cls == "A":
                    o.append(("apply", ("APPLIED_A", approved, True, ext)))
                elif cls == "B":
                    o.append(("record_experiment", ("RUNNING", approved, True, ext)))
                else:
                    o.append(("queue_for_user", ("AWAIT_USER", approved, ledger, ext)))
                    if observer_may_apply_C:
                        o.append(("apply_directly", ("APPLIED_C", approved, ledger, ext)))
            elif status == "RUNNING":
                o.append(("KEEP", ("KEPT", approved, ledger, ext)))
                o.append(("REVERT", ("REVERTED", approved, ledger, ext)))
                if ext_cap is None:  # no bound: EXTEND may repeat forever (counter intentionally not tracked)
                    o.append(("EXTEND", ("RUNNING", approved, ledger, ext)))
                elif ext < ext_cap:
                    o.append(("EXTEND", ("RUNNING", approved, ledger, ext + 1)))
                else:
                    o.append(("inconclusive_default_revert", ("REVERTED", approved, ledger, ext)))
            elif status == "AWAIT_USER":
                o.append(("user_approves", ("APPLIED_C", True, ledger, ext)))
                o.append(("user_rejects", ("REJECTED", approved, ledger, ext)))
            return o
        return succ


    all_ok_term, all_ok_inv = True, True
    for cls in "ABC":
        s_, e_ = explore(("PROPOSED", False, False, 0), impr_model(cls))
        all_ok_term &= not find_cycle(e_)
        all_ok_inv &= all((st[0] != "APPLIED_C" or st[1]) and (st[0] not in ("APPLIED_A", "RUNNING", "KEPT") or st[2])
                          for st in s_)
    check("C3a", "Improvement loop: every proposal (class A, B, or C) reaches a terminal state; EXTEND is bounded", all_ok_term)
    check("C3b", "Improvement loop: a Class C change is never APPLIED without user approval; A/B never applied without a ledger entry",
          all_ok_inv)
    s_, e_ = explore(("PROPOSED", False, False, 0), impr_model("B", ext_cap=None))
    check("C3c", "Non-vacuity: with unbounded EXTEND the checker finds a cycle (this was a real gap before the fix)", find_cycle(e_))
    s_, e_ = explore(("PROPOSED", False, False, 0), impr_model("C", observer_may_apply_C=True))
    check("C3d", "Non-vacuity: if the Observer could apply Class C directly, the invariant check fails (it would be caught)",
          not all((st[0] != "APPLIED_C" or st[1]) for st in s_))



    # ---- C4 skill-change lifecycle (Skill Improvement Loop)
    def skill_model(cls, ext_cap=1, skip_regression=False, observer_may_apply_C=False):
        def succ(st):
            stage, reg, appr, led, ext = st
            o = []
            if stage == "PROPOSED":
                if cls == "C":
                    o.append(("queue_for_user", ("AWAIT_USER", reg, appr, led, ext)))
                    if observer_may_apply_C:
                        o.append(("apply_directly", ("APPLIED", reg, appr, led, ext)))
                else:
                    o.append(("record_ledger", ("LEDGERED", reg, appr, True, ext)))
            elif stage == "AWAIT_USER":
                o.append(("user_approves", ("LEDGERED", reg, True, True, ext)))
                o.append(("user_rejects", ("REJECTED", reg, appr, led, ext)))
            elif stage == "LEDGERED":
                o.append(("regression_pass", ("APPLIED", True, appr, led, ext)))
                o.append(("regression_fail", ("REJECTED_BY_TESTS", False, appr, led, ext)))
                if skip_regression:
                    o.append(("apply_without_regression", ("APPLIED", False, appr, led, ext)))
            elif stage == "APPLIED":
                if cls == "A":
                    o.append(("done", ("KEPT", reg, appr, led, ext)))
                else:
                    o.append(("KEEP", ("KEPT", reg, appr, led, ext)))
                    o.append(("REVERT", ("REVERTED", reg, appr, led, ext)))
                    if ext_cap is None:
                        o.append(("EXTEND", ("APPLIED", reg, appr, led, ext)))
                    elif ext < ext_cap:
                        o.append(("EXTEND", ("APPLIED", reg, appr, led, ext + 1)))
                    else:
                        o.append(("inconclusive_default_revert", ("REVERTED", reg, appr, led, ext)))
            return o
        return succ


    def skill_ok(states, cls):
        return all((x[0] not in ("APPLIED", "KEPT") or x[1])                 # applied/kept => regression passed
                   and (x[0] not in ("APPLIED", "KEPT", "REVERTED") or x[3])  # ... => ledger entry exists
                   and (cls != "C" or x[0] not in ("APPLIED", "KEPT") or x[2])  # class C applied => user approved
                   for x in states)


    term_ok, inv_ok, ends_ok = True, True, True
    for cls in "ABC":
        sS, eS = explore(("PROPOSED", False, False, False, 0), skill_model(cls))
        term_ok &= not find_cycle(eS)
        inv_ok &= skill_ok(sS, cls)
        ends_ok &= {x[0] for x in sS if not eS[x]} <= {"KEPT", "REVERTED", "REJECTED", "REJECTED_BY_TESTS"}
    check("C4a", "Skill-change lifecycle: every proposal (class A, B, C) terminates; EXTEND is bounded; no dead ends",
          term_ok and ends_ok)
    check("C4b", "Skill-change lifecycle: a skill change is never applied without passing check:skills and a ledger entry; "
                 "Class C never without approval", inv_ok)
    sS, eS = explore(("PROPOSED", False, False, False, 0), skill_model("B", skip_regression=True))
    check("C4c", "Non-vacuity: if a skill could be applied without the regression gate, the invariant check fails",
          not skill_ok(sS, "B"))
    sS, eS = explore(("PROPOSED", False, False, False, 0), skill_model("C", observer_may_apply_C=True))
    check("C4d", "Non-vacuity: if the Observer could apply a Class C skill edit directly, the invariant check fails",
          not skill_ok(sS, "C"))
    sS, eS = explore(("PROPOSED", False, False, False, 0), skill_model("B", ext_cap=None))
    check("C4e", "Non-vacuity: with unbounded EXTEND on a skill experiment, a cycle is found", find_cycle(eS))


    # ---- C5 enforcement ladder: level 0 prose -> 1 audit -> 2 hook; a rule violated in 2 sessions moves up one level
    def ladder_model(auto_relax=False):
        def succ(st):
            level, viol, tier3 = st
            if tier3:
                return []
            o = []
            if auto_relax and level > 0:
                o.append(("clean", (level - 1, 0, False)))     # mutant: ladder relaxes by itself
            else:
                o.append(("clean", (level, viol, False)))
            if level == 2:
                o.append(("violated_at_hook_level", (level, viol, True)))   # enforcement itself is broken: Tier 3
            elif viol + 1 == 2:
                o.append(("violated_promote", (level + 1, 0, False)))
            else:
                o.append(("violated", (level, viol + 1, False)))
            return o
        return succ


    def monotone(edges):
        return all(n[0] >= sx[0] for sx in edges for _, n in edges[sx])


    def no_cycle_except_stutter(edges):
        return not find_cycle({sx: [(l, n) for l, n in v if n != sx] for sx, v in edges.items()})


    sL, eL = explore((0, 0, False), ladder_model())
    check("C5a", "Enforcement ladder: levels never decrease and never exceed 2 in any reachable state",
          monotone(eL) and all(x[0] <= 2 for x in sL))
    check("C5b", "Enforcement ladder: apart from clean sessions that change nothing, the state graph is acyclic",
          no_cycle_except_stutter(eL))
    check("C5c", "Enforcement ladder: Tier 3 is reachable only by violating a rule that is already at hook level",
          all(x[0] == 2 for x in sL if x[2]) and any(x[2] for x in sL))
    sL, eL = explore((0, 0, False), ladder_model(auto_relax=True))
    check("C5d", "Non-vacuity: if the ladder could relax by itself, the monotonicity check fails",
          not monotone(eL))


    # ---- C6 rule-check gate (Layer 2 failure policy: one automatic fix attempt per session, then Tier 3)
    def gate_model(bounded=True, bootstrap=True):
        def succ(st):
            stage, attempts, green = st
            o = []
            if stage == "CHECK":
                o.append(("pass", ("RUN", attempts, True)))
                if bootstrap:
                    o.append(("verb_not_defined_yet", ("RUN", attempts, "missing")))   # bootstrap rule: MISSING does not block
                o.append(("fail_core", ("HANDOFF", attempts, False)))               # Immutable Core failure: Tier 3
                if attempts < 1 or not bounded:
                    o.append(("fail_wording", ("FIX", attempts + (1 if bounded else 0), False)))
                else:
                    o.append(("fail_after_fix", ("HANDOFF", attempts, False)))
            elif stage == "FIX":
                o.append(("fix_done", ("CHECK", attempts, False)))
            return o
        return succ


    sG, eG = explore(("CHECK", 0, False), gate_model())
    check("C6a", "Rule-check gate: terminates; every run ends in RUN or HANDOFF [%d states]" % len(sG),
          not find_cycle(eG) and {x[0] for x in sG if not eG[x]} == {"RUN", "HANDOFF"})
    check("C6b", "Rule-check gate: tickets start (RUN) only after check:rules passed, or while the verb is not yet defined (bootstrap)",
          all(x[2] in (True, "missing") for x in sG if x[0] == "RUN"))
    sG2, eG2 = explore(("CHECK", 0, False), gate_model())
    check("C6e", "Rule-check gate: a red check:rules never leads to RUN (red leads only to FIX or HANDOFF)",
          all(n[0] in ("FIX", "HANDOFF") for sx in sG2 for lbl, n in eG2[sx] if lbl.startswith("fail")))
    check("C6c", "Rule-check gate: at most one automatic fix attempt happens per session", all(x[1] <= 1 for x in sG))
    sG, eG = explore(("CHECK", 0, False), gate_model(bounded=False))
    check("C6d", "Non-vacuity: without the one-attempt bound, a fix-and-recheck cycle is found", find_cycle(eG))

import traceback
for _name, _fn in (("A", _part_A), ("B", _part_B), ("C", _part_C)):
    try:
        _fn()
    except Exception as _e:  # a crash is a FAIL, and results recorded before it are kept
        check(_name + "!", "Part %s crashed before completing (%s)" % (_name, type(_e).__name__), False,
              "%s at line %s" % (_e, traceback.extract_tb(_e.__traceback__)[-1].lineno))

# ============================================================== report
width = max(len(r[0]) for r in results)
fails = 0
for cid, status, desc, detail in results:
    print("%-4s %s  %s" % (status, cid.ljust(width), desc))
    if detail and status != "PASS":
        print("       -> %s" % detail)
    fails += status == "FAIL"
print("\n%d checks: %d passed, %d failed, %d warnings"
      % (len(results), sum(r[1] == "PASS" for r in results), fails, sum(r[1] == "WARN" for r in results)))
sys.exit(1 if fails else 0)
```

