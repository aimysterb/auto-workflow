"""Scenario tests for the driver loop, using a scripted agent instead of a model.

The test project's check is `test ! -e BROKEN`: it passes unless a file named
BROKEN exists, so a scripted step "breaks" the build by writing that file and
"fixes" it by deleting it.
"""
import json
import subprocess
import sys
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
    assert drive.main(["run", str(root)]) == 0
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
    assert drive.main(["run", str(root)]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix"]
    fix_prompt = Path(str(project.tmp / "calls.log") + ".T-1.fix.prompt").read_text()
    assert '"summary": "wrong"' in fix_prompt


def test_minor_findings_do_not_trigger_a_fix(project):
    minor = {"findings": [{"severity": "minor", "summary": "naming"}]}
    root = project([ticket("T-1")], {"T-1": {"review": {"report": minor}}})
    assert drive.main(["run", str(root)]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review"]


def test_review_sees_criteria_and_check_result_but_no_implementer_report(project):
    root = project([ticket("T-1")], {"T-1": {"execute": {
        "files": {"BROKEN": ""}, "report": {"status": "done", "summary": "SECRET-SELF-ASSESSMENT"}},
        "fix": {"delete": ["BROKEN"]}}})
    assert drive.main(["run", str(root)]) == 0
    review_prompt = Path(str(project.tmp / "calls.log") + ".T-1.review.prompt").read_text()
    assert "T-1 works" in review_prompt and "FAILED" in review_prompt
    assert "SECRET-SELF-ASSESSMENT" not in review_prompt


def test_failing_ticket_is_capped_at_four_sessions_then_blocked(project):
    root = project([ticket("T-1"), ticket("T-2", "T-1"), ticket("T-3")], {
        "T-1": {"execute": {"files": {"BROKEN": "", "partial.txt": "wip"}},
                "debug": {"report": {"status": "blocked", "summary": "root cause unknown",
                                     "options": "rewrite or drop", "recommendation": "rewrite"}}},
        "T-3": {"execute": {"files": {"three.txt": "3"}}}})
    assert drive.main(["run", str(root)]) == 2
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix", "T-1 debug",
                              "T-3 execute", "T-3 review"]
    assert statuses(root) == {"T-1": "blocked", "T-2": "todo", "T-3": "done"}
    # the failed work stays on its branch and never reaches main
    assert not (root / "BROKEN").exists() and not (root / "partial.txt").exists()
    assert "partial.txt" in git(root, "ls-tree", "-r", "--name-only", "wf/T-1")
    queue = (root / ".workflow/pending-decisions.md").read_text()
    assert "## D-1" in queue and "T-1" in queue and "rewrite or drop" in queue and "check-3.log" in queue
    handoff = (root / ".workflow/HANDOFF.md").read_text()
    assert "T-2 title T-2: waits on T-1" in handoff and "D-1" in handoff
    assert [e["event"] for e in events(root)].count("escalation") == 1


def test_debug_pass_can_rescue_a_ticket(project):
    root = project([ticket("T-1")], {"T-1": {"execute": {"files": {"BROKEN": ""}},
                                             "debug": {"delete": ["BROKEN"]}}})
    assert drive.main(["run", str(root)]) == 0
    assert calls(project) == ["T-1 execute", "T-1 review", "T-1 fix", "T-1 debug"]
    assert statuses(root) == {"T-1": "done"}


def test_tier3_parks_the_ticket_and_tier2_is_logged(project):
    report = {"status": "blocked", "summary": "needs a paid API",
              "assumptions": [{"assumption": "dates are UTC", "why": "simplest", "how_to_veto": "say so"}],
              "decisions_needed": [{"question": "Pay for the API?", "options": "yes/no",
                                    "recommendation": "no"}]}
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"report": report}}})
    assert drive.main(["run", str(root)]) == 2
    assert calls(project) == ["T-1 execute", "T-2 execute", "T-2 review"]  # T-1 is not reviewed or merged
    assert statuses(root) == {"T-1": "blocked", "T-2": "done"}
    queue = (root / ".workflow/pending-decisions.md").read_text()
    assert queue.count("## D-") == 1 and "Pay for the API?" in queue
    assert "dates are UTC" in (root / ".workflow/assumptions.md").read_text()
    tiers = sorted(e["tier"] for e in events(root) if e["event"] == "decision")
    assert tiers == [2, 3]


def test_agent_failure_halts_the_run_and_leaves_the_ticket_retryable(project):
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"exit": 1, "raw": "boom"}}})
    assert drive.main(["run", str(root)]) == 3
    assert calls(project) == ["T-1 execute"]
    assert statuses(root) == {"T-1": "todo", "T-2": "todo"}
    assert "Run halted" in (root / ".workflow/HANDOFF.md").read_text()
    # a second run picks the ticket up again on a fresh branch
    project([ticket("T-1"), ticket("T-2")])
    assert drive.main(["run", str(root)]) == 0
    assert statuses(root) == {"T-1": "done", "T-2": "done"}


def test_unusable_review_report_blocks_instead_of_passing_unreviewed(project):
    root = project([ticket("T-1")], {"T-1": {"review": {"raw": "looks fine to me"}}})
    assert drive.main(["run", str(root)]) == 2
    assert statuses(root) == {"T-1": "blocked"}


def test_refused_tool_calls_are_logged(project):
    # First real run: the reviewer tried to re-run the tests and was refused; only the raw
    # transcript showed it.
    denial = {"tool_name": "Bash", "tool_use_id": "x",
              "tool_input": {"command": "python3 -m unittest", "description": "rerun"}}
    root = project([ticket("T-1")], {"T-1": {"review": {"denials": [denial]}}})
    assert drive.main(["run", str(root)]) == 0
    sessions = {e["step"]: e for e in events(root) if e["event"] == "session"}
    assert sessions["review"]["denied"] == ["Bash: python3 -m unittest"]
    assert sessions["execute"]["denied"] == []


def test_review_that_edits_files_is_rejected(project):
    root = project([ticket("T-1")], {"T-1": {"review": {"files": {"sneaky.txt": "x"}}}})
    assert drive.main(["run", str(root)]) == 2
    assert not (root / "sneaky.txt").exists()


def test_session_timeout_blocks_the_ticket_and_the_run_continues(project):
    root = project([ticket("T-1"), ticket("T-2")], {"T-1": {"execute": {"sleep": 5}}},
                   session_timeout_s=1)
    assert drive.main(["run", str(root)]) == 2
    assert statuses(root) == {"T-1": "blocked", "T-2": "done"}


def test_max_tickets_and_cost_cap_stop_the_run(project):
    root = project([ticket("T-1"), ticket("T-2"), ticket("T-3")])
    assert drive.main(["run", str(root), "--max-tickets", "1"]) == 3
    assert statuses(root) == {"T-1": "done", "T-2": "todo", "T-3": "todo"}
    project([ticket("T-2"), ticket("T-3")], max_cost_usd=0.02)  # each ticket costs 0.02 here
    assert drive.main(["run", str(root)]) == 3
    assert statuses(root) == {"T-2": "done", "T-3": "todo"}


def test_dirty_working_tree_is_refused(project):
    root = project([ticket("T-1")])
    (root / "uncommitted.txt").write_text("mine")
    with pytest.raises(SystemExit):
        drive.main(["run", str(root)])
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
        drive.main(["run", str(root)])
    assert calls(project) == []
    assert git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"


def test_extract_report_takes_the_last_json_fence():
    text = 'intro\n```json\n{"a": 1}\n```\nmore\n```json\n{"status": "done"}\n```\n'
    assert drive.extract_report(text) == {"status": "done"}
    assert drive.extract_report('{"findings": []}') == {"findings": []}
    assert drive.extract_report("no json here") is None
    assert drive.parse_cli_output('[{"type":"system"},{"type":"result","result":"x"}]')["result"] == "x"
