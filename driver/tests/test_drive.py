"""Scenario tests for the driver loop, using a scripted agent instead of a model.

The test project's check is `test ! -e BROKEN`: it passes unless a file named
BROKEN exists, so a scripted step "breaks" the build by writing that file and
"fixes" it by deleting it.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drive  # noqa: E402

FAKE = str(Path(__file__).with_name("fake_agent.py"))
MAJOR = {"findings": [{"severity": "major", "file": "a.txt", "summary": "wrong", "expected": "right"}]}


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    (root / ".workflow").mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("toy\n")
    git(root, "add", "README.md")
    git(root, "commit", "-q", "-m", "init")
    monkeypatch.setenv("WF_FAKE_LOG", str(tmp_path / "calls.log"))
    monkeypatch.setenv("WF_FAKE_SCENARIO", str(tmp_path / "scenario.json"))

    def setup(tickets, scenario=None, **config):
        cfg = {"check": "test ! -e BROKEN", "run": "cat README.md",
               "agent_cmd": [sys.executable, FAKE], "exec_args": [], "review_args": [], **config}
        (root / ".workflow/config.json").write_text(json.dumps(cfg))
        (root / ".workflow/tickets.json").write_text(json.dumps(tickets))
        (tmp_path / "scenario.json").write_text(json.dumps(scenario or {}))
        return root

    setup.root, setup.tmp = root, tmp_path
    return setup


def ticket(tid, *deps):
    return {"id": tid, "title": f"title {tid}", "description": "do it",
            "acceptance": [f"{tid} works"], "depends_on": list(deps)}


def calls(project):
    log = project.tmp / "calls.log"
    return log.read_text().splitlines() if log.exists() else []


def statuses(root):
    return {t["id"]: t["status"] for t in json.loads((root / ".workflow/tickets.json").read_text())}


def events(root):
    return [json.loads(line) for line in (root / ".workflow/events.jsonl").read_text().splitlines()]


def test_happy_path_runs_two_sessions_per_ticket_and_merges(project):
    root = project([ticket("T-1"), ticket("T-2", "T-1")], {
        "T-1": {"execute": {"files": {"one.txt": "1"}}},
        "T-2": {"execute": {"files": {"two.txt": "2"}}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review", "T-2 execute", "T-2 review"]
    assert statuses(root) == {"T-1": "done", "T-2": "done"}
    assert git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
    assert (root / "one.txt").exists() and (root / "two.txt").exists()
    assert git(root, "branch", "--list", "wf/*").strip() == ""
    assert git(root, "status", "--porcelain").strip() == ""  # .workflow/ stays out of git
    handoff = (root / ".workflow/HANDOFF.md").read_text()
    assert "T-1 works" in handoff and "**pass**" in handoff and "cat README.md" in handoff
    kinds = [e["event"] for e in events(root)]
    assert kinds[0] == "run_start" and kinds[-1] == "run_end" and "handoff" in kinds
    assert all({"ts", "run", "event"} <= set(e) for e in events(root))


def test_major_finding_gets_exactly_one_fix_pass(project):
    root = project([ticket("T-1")], {"T-1": {"review": {"report": MAJOR}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix"]
    fix_prompt = Path(str(project.tmp / "calls.log") + ".T-1.fix.prompt").read_text()
    assert '"summary": "wrong"' in fix_prompt


def test_minor_findings_do_not_trigger_a_fix(project):
    minor = {"findings": [{"severity": "minor", "summary": "naming"}]}
    root = project([ticket("T-1")], {"T-1": {"review": {"report": minor}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review"]


def test_review_sees_criteria_and_check_result_but_no_implementer_report(project):
    root = project([ticket("T-1")], {"T-1": {"execute": {
        "files": {"BROKEN": ""}, "report": {"status": "done", "summary": "SECRET-SELF-ASSESSMENT"}},
        "fix": {"delete": ["BROKEN"]}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    review_prompt = Path(str(project.tmp / "calls.log") + ".T-1.review.prompt").read_text()
    assert "T-1 works" in review_prompt and "FAILED" in review_prompt
    assert "SECRET-SELF-ASSESSMENT" not in review_prompt


def test_failing_ticket_is_capped_at_four_sessions_then_blocked(project):
    root = project([ticket("T-1"), ticket("T-2", "T-1"), ticket("T-3")], {
        "T-1": {"execute": {"files": {"BROKEN": "", "partial.txt": "wip"}},
                "debug": {"report": {"status": "blocked", "summary": "root cause unknown",
                                     "options": "rewrite or drop", "recommendation": "rewrite"}}},
        "T-3": {"execute": {"files": {"three.txt": "3"}}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix", "T-1 debug",
                              "T-3 execute", "T-3 review"]
    assert statuses(root) == {"T-1": "blocked", "T-2": "todo", "T-3": "done"}
    # the failed work stays on its branch and never reaches main
    assert not (root / "BROKEN").exists() and not (root / "partial.txt").exists()
    assert "partial.txt" in git(root, "ls-tree", "-r", "--name-only", "wf/T-1")
    queue = (root / ".workflow/DECISIONS.md").read_text()
    assert "## D-1" in queue and "T-1" in queue and "rewrite or drop" in queue and "check-3.log" in queue
    handoff = (root / ".workflow/HANDOFF.md").read_text()
    assert "T-2 title T-2: waits on T-1" in handoff and "D-1" in handoff
    assert [e["event"] for e in events(root)].count("escalation") == 1


def test_debug_pass_can_rescue_a_ticket(project):
    root = project([ticket("T-1")], {"T-1": {"execute": {"files": {"BROKEN": ""}},
                                             "debug": {"delete": ["BROKEN"]}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix", "T-1 debug"]
    assert statuses(root) == {"T-1": "done"}


def test_tier3_parks_the_ticket_and_tier2_is_logged(project):
    report = {"status": "blocked", "summary": "needs a paid API",
              "assumptions": [{"assumption": "dates are UTC", "why": "simplest", "how_to_veto": "say so"}],
              "decisions_needed": [{"question": "Pay for the API?", "options": "yes/no",
                                    "recommendation": "no"}]}
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"report": report}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert calls(project) == ["T-1 execute", "T-2 execute", "T-2 review"]  # T-1 is not reviewed or merged
    assert statuses(root) == {"T-1": "blocked", "T-2": "done"}
    queue = (root / ".workflow/DECISIONS.md").read_text()
    assert queue.count("## D-") == 1 and "Pay for the API?" in queue
    assert "dates are UTC" in (root / ".workflow/assumptions.md").read_text()
    tiers = sorted(e["tier"] for e in events(root) if e["event"] == "decision")
    assert tiers == [2, 3]


def test_agent_failure_halts_the_run_and_leaves_the_ticket_retryable(project):
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"exit": 1, "raw": "boom"}}})
    assert drive.main(["-C", str(root), "run"]) == 3
    assert calls(project) == ["T-1 execute"]
    assert statuses(root) == {"T-1": "todo", "T-2": "todo"}
    assert "Run halted" in (root / ".workflow/HANDOFF.md").read_text()
    # a second run picks the ticket up again on a fresh branch
    project([ticket("T-1"), ticket("T-2")])
    assert drive.main(["-C", str(root), "run"]) == 0
    assert statuses(root) == {"T-1": "done", "T-2": "done"}


def test_unusable_review_report_blocks_instead_of_passing_unreviewed(project):
    root = project([ticket("T-1")], {"T-1": {"review": {"raw": "looks fine to me"}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert statuses(root) == {"T-1": "blocked"}


def test_refused_tool_calls_are_logged(project):
    # First real run: the reviewer tried to re-run the tests and was refused; only the raw
    # transcript showed it.
    denial = {"tool_name": "Bash", "tool_use_id": "x",
              "tool_input": {"command": "python3 -m unittest", "description": "rerun"}}
    root = project([ticket("T-1")], {"T-1": {"review": {"denials": [denial]}}})
    assert drive.main(["-C", str(root), "run"]) == 0
    sessions = {e["step"]: e for e in events(root) if e["event"] == "session"}
    assert sessions["review"]["denied"] == ["Bash: python3 -m unittest"]
    assert sessions["execute"]["denied"] == []


def test_review_that_edits_files_is_rejected(project):
    root = project([ticket("T-1")], {"T-1": {"review": {"files": {"sneaky.txt": "x"}}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert not (root / "sneaky.txt").exists()


def test_session_timeout_blocks_the_ticket_and_the_run_continues(project):
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"sleep": 5}}},
                   session_timeout_s=1)
    assert drive.main(["-C", str(root), "run"]) == 2
    assert statuses(root) == {"T-1": "blocked", "T-2": "done"}


def test_max_tickets_and_cost_cap_stop_the_run(project):
    root = project([ticket("T-1"), ticket("T-2"), ticket("T-3")])
    assert drive.main(["-C", str(root), "run", "--max-tickets", "1"]) == 3
    assert statuses(root) == {"T-1": "done", "T-2": "todo", "T-3": "todo"}
    project([ticket("T-2"), ticket("T-3")], max_cost_usd=0.02)  # each ticket costs 0.02 here
    assert drive.main(["-C", str(root), "run"]) == 3
    assert statuses(root) == {"T-2": "done", "T-3": "todo"}


def test_dirty_working_tree_is_refused(project):
    root = project([ticket("T-1")])
    (root / "uncommitted.txt").write_text("mine")
    with pytest.raises(SystemExit):
        drive.main(["-C", str(root), "run"])
    assert calls(project) == []


def test_missing_git_identity_is_refused_before_any_session(project, monkeypatch):
    # First real run: identity was only in another repo's local config, so the commit after the
    # paid execute session failed and left the project on the ticket branch with staged work.
    root = project([ticket("T-1")])
    for var in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME",
                "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    git(root, "config", "--unset", "user.name")
    git(root, "config", "--unset", "user.email")
    git(root, "config", "user.useConfigOnly", "true")  # no guessing from the hostname
    with pytest.raises(SystemExit, match="identity"):
        drive.main(["-C", str(root), "run"])
    assert calls(project) == []
    assert git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"


def test_extract_report_takes_the_last_json_fence():
    text = 'intro\n```json\n{"a": 1}\n```\nmore\n```json\n{"status": "done"}\n```\n'
    assert drive.extract_report(text) == {"status": "done"}
    assert drive.extract_report('{"findings": []}') == {"findings": []}
    assert drive.extract_report("no json here") is None
    assert drive.parse_cli_output('[{"type":"system"},{"type":"result","result":"x"}]')["result"] == "x"


# ---- decisions, sessions and hardening ------------------------------------

def test_answering_a_tier3_question_requeues_the_ticket_with_guidance(project):
    report = {"status": "blocked", "summary": "needs a choice", "assumptions": [], "limitations": [],
              "decisions_needed": [{"question": "Which colour?", "options": "red/blue",
                                    "recommendation": "blue"}]}
    root = project([ticket("T-1")], {"T-1": {"execute": {"report": report}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert statuses(root) == {"T-1": "blocked"}
    assert drive.main(["-C", str(root), "answer", "D-1", "yes"]) == 0
    assert statuses(root) == {"T-1": "todo"}
    project([json.loads((root / ".workflow/tickets.json").read_text())[0]])  # scenario: now succeeds
    assert drive.main(["-C", str(root), "run"]) == 0
    prompt = Path(str(project.tmp / "calls.log") + ".T-1.execute.prompt").read_text()
    assert "Guidance from the person" in prompt and "Which colour? Answer: blue" in prompt
    decisions = json.loads((root / ".workflow/decisions.json").read_text())
    assert decisions[0]["status"] == "answered" and decisions[0]["accepted"] is True


def test_session_over_its_budget_blocks_only_that_ticket(project):
    over = {"exit": 1, "result": {"subtype": "error_max_budget_usd", "is_error": True}}
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": over}}, session_max_usd=0.5)
    assert drive.main(["-C", str(root), "run"]) == 2
    assert statuses(root) == {"T-1": "blocked", "T-2": "done"}
    assert "cost limit" in json.loads((root / ".workflow/tickets.json").read_text())[0]["blocked_reason"]
    argv = json.loads(Path(str(project.tmp / "calls.log") + ".T-1.execute.argv").read_text())
    assert argv[argv.index("--max-budget-usd") + 1] == "0.5"


def test_a_process_left_running_by_a_session_does_not_hang_the_run(project, monkeypatch):
    # A dev server started by an agent keeps the session's output open after the agent exits.
    monkeypatch.setattr(sys.modules["core"], "LINGER_GRACE_S", 1)
    root = project([ticket("T-1")], {"T-1": {"execute": {"linger": 60}}}, session_timeout_s=30)
    started = time.monotonic()
    assert drive.main(["-C", str(root), "run"]) == 0
    assert time.monotonic() - started < 20
    execute = next(e for e in events(root) if e["event"] == "session" and e["step"] == "execute")
    assert execute["outcome"] == "ok" and execute["lingered"] is True


def test_sessions_are_isolated_and_reports_are_structured(project):
    root = project([ticket("T-1")])
    assert drive.main(["-C", str(root), "run"]) == 0
    argv = json.loads(Path(str(project.tmp / "calls.log") + ".T-1.review.argv").read_text())
    assert "--json-schema" in argv and "--strict-mcp-config" in argv
    assert argv[argv.index("--setting-sources") + 1] == "project,local"
    assert argv[argv.index("--effort") + 1] == "high"


# ---- front stages: idea -> intake -> spec -> approval ------------------------

SPEC_DRAFT = "# Thing: specification\n\nStatus: draft\n\n## Intent\nmake a thing\n"


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    """A brand-new project created by `wf new`, with a scripted agent."""
    for var, value in (("GIT_AUTHOR_NAME", "Owner"), ("GIT_AUTHOR_EMAIL", "o@example.com"),
                       ("GIT_COMMITTER_NAME", "Owner"), ("GIT_COMMITTER_EMAIL", "o@example.com")):
        monkeypatch.setenv(var, value)
    monkeypatch.setenv("WF_FAKE_LOG", str(tmp_path / "calls.log"))
    monkeypatch.setenv("WF_FAKE_SCENARIO", str(tmp_path / "scenario.json"))
    root = drive.create(tmp_path / "app", "I want a page that shows my plants and when to water them.")
    cfg = {"agent_cmd": [sys.executable, FAKE]}
    (root / ".workflow/config.json").write_text(json.dumps(cfg))

    def scenario(steps):
        (tmp_path / "scenario.json").write_text(json.dumps(steps))
        return root

    scenario.root, scenario.tmp = root, tmp_path
    return scenario


def fprompt(fresh, label, step):
    return Path(str(fresh.tmp / "calls.log") + f".{label}.{step}.prompt").read_text()


def open_ids(root):
    return [d["id"] for d in json.loads((root / ".workflow/decisions.json").read_text())
            if d["status"] == "open"]


def test_idea_to_approved_spec(fresh, capsys):
    intake = {"understanding": "A plant-watering page for one person.", "assumptions": [
                  {"assumption": "single user", "why": "personal tool", "how_to_veto": "say so"}],
              "questions": [
                  {"question": "Phone or desktop?", "options": ["phone", "desktop"],
                   "recommendation": "phone first"},
                  {"question": "Reminders?", "options": "none / email", "recommendation": "none"}]}
    check = {"questions": [
        {"question": "What does an empty list show?", "why": "gap", "owner": "author",
         "options": "a hint / nothing", "recommendation": "a hint"},
        {"question": "Share with family?", "why": "changes accounts", "owner": "user",
         "options": ["no", "yes"], "recommendation": "no"}]}
    spec = {"files": {"docs/SPEC.md": SPEC_DRAFT}}
    root = fresh({"intake": {"intake": {"report": intake}},
                  "spec": {"spec-write": spec, "spec-check": {"report": check},
                           "spec-revise": {"files": {"docs/SPEC.md": SPEC_DRAFT + "\nrevised\n"}}}})

    # 1. intake: questions for the person, nothing written to the repository
    assert drive.main(["-C", str(root), "run"]) == 2
    assert calls(fresh) == ["intake intake"]
    assert open_ids(root) == ["D-1", "D-2"]
    assert "plant-watering" in (root / ".workflow/understanding.md").read_text()
    assert "single user" in (root / ".workflow/assumptions.md").read_text()
    assert "plants and when to water" in fprompt(fresh, "intake", "intake")
    drive.main(["-C", str(root)])
    assert "answer D-1 yes" in capsys.readouterr().out

    # 2. answers, then the spec: write, cold check, settle the author's question, ask the user's
    drive.main(["-C", str(root), "answer", "D-1", "yes"])
    drive.main(["-C", str(root), "answer", "D-2", "email me on Sundays"])
    assert drive.main(["-C", str(root), "run"]) == 2
    assert calls(fresh)[1:] == ["spec spec-write", "spec spec-check", "spec spec-revise"]
    write = fprompt(fresh, "spec", "spec-write")
    assert "phone first" in write and "accepted the recommendation" in write
    assert "email me on Sundays" in write and "in their words" in write and "single user" in write
    assert "What does an empty list show?" in fprompt(fresh, "spec", "spec-revise")
    assert open_ids(root) == ["D-3"]  # only the user's question reaches the person
    assert "Spec: first draft" in git(root, "log", "--format=%s")

    # 3. the person's answer is written in, then the spec waits for approval
    drive.main(["-C", str(root), "answer", "D-3", "only my partner"])
    assert drive.main(["-C", str(root), "run"]) == 2
    assert "only my partner" in fprompt(fresh, "spec", "spec-revise")
    assert json.loads((root / ".workflow/state.json").read_text())["stage"] == "spec-approval"
    assert drive.main(["-C", str(root), "run"]) == 2  # nothing to do without the person
    assert len(calls(fresh)) == 5

    # 4. feedback revises; approval stamps and commits the spec
    assert drive.main(["-C", str(root), "feedback", "Add a photo per plant."]) == 0
    assert "Add a photo per plant." in fprompt(fresh, "spec", "spec-revise")
    assert drive.main(["-C", str(root), "approve"]) == 0
    spec_text = (root / "docs/SPEC.md").read_text()
    assert "Status: approved" in spec_text and "by Owner" in spec_text
    assert git(root, "log", "-1", "--format=%s").strip() == "Spec: approved"
    assert git(root, "status", "--porcelain").strip() == ""
    assert json.loads((root / ".workflow/state.json").read_text())["stage"] == "plan"


def test_spec_writer_that_touches_other_files_is_undone(fresh):
    root = fresh({"spec": {"spec-write": {"files": {"docs/SPEC.md": SPEC_DRAFT,
                                                    "src/app.py": "print('eager')"}}}})
    assert drive.main(["-C", str(root), "run"]) == 3  # intake had no questions, so the spec ran
    assert not (root / "src/app.py").exists() and not (root / "docs/SPEC.md").exists()
    assert json.loads((root / ".workflow/state.json").read_text())["stage"] == "spec"


def test_intake_that_writes_files_is_undone(fresh):
    root = fresh({"intake": {"intake": {"files": {"notes.md": "x"}}}})
    assert drive.main(["-C", str(root), "run"]) == 3
    assert not (root / "notes.md").exists()
    assert json.loads((root / ".workflow/state.json").read_text())["stage"] == "intake"


def test_spec_without_user_questions_goes_straight_to_approval(fresh):
    root = fresh({"spec": {"spec-write": {"files": {"docs/SPEC.md": SPEC_DRAFT}}}})
    assert drive.main(["-C", str(root), "run"]) == 2
    assert calls(fresh) == ["intake intake", "spec spec-write", "spec spec-check"]
    assert json.loads((root / ".workflow/state.json").read_text())["stage"] == "spec-approval"
