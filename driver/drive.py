#!/usr/bin/env python3
"""Outer driver for the autonomous development workflow (v0).

Runs tickets one at a time. Every step of a ticket is a fresh, headless agent
session. The driver itself owns git, runs the check command, writes the event
log and decides DONE or BLOCKED, so nothing depends on an agent's own claim
that its work is finished.

Per ticket, at most four sessions:

    execute -> check -> review -> [fix -> check -> [debug -> check]] -> DONE | BLOCKED

A blocked ticket is parked with an entry in the decision queue and the run
moves on to whatever does not depend on it.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from string import Template

PROMPTS = Path(__file__).resolve().parent / "prompts"

DEFAULTS = {
    "check": None,  # required: shell command that exits 0 when the project is healthy
    "run": "",  # how a person runs the result; shown in the handoff
    "agent_cmd": ["claude", "-p", "--output-format", "json"],
    "exec_args": ["--permission-mode", "acceptEdits",
                  "--allowedTools", "Bash,Read,Edit,Write,Glob,Grep"],
    "review_args": ["--allowedTools",
                    "Read,Glob,Grep,Bash(git diff:*),Bash(git log:*),Bash(git show:*)"],
    "exec_model": None,
    "review_model": None,
    "session_timeout_s": 1800,
    "check_timeout_s": 600,
    "max_cost_usd": None,
}

BLOCKING = ("critical", "major")
FENCE = re.compile(r"```(?:json)?\s*\n(.*?)\n\s*```", re.S)


class Halt(Exception):
    """The run cannot continue (the agent itself is unavailable)."""


class Blocked(Exception):
    """This ticket cannot be finished; park it and carry on with others."""

    def __init__(self, reason, evidence="", advice=None, queued=False):
        super().__init__(reason)
        self.reason, self.evidence, self.advice, self.queued = reason, evidence, advice or {}, queued


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tail(text, lines=40):
    return "\n".join((text or "").strip().splitlines()[-lines:])


def parse_cli_output(raw):
    """The agent CLI prints one JSON result object (or a JSON array ending in one)."""
    try:
        data = json.loads(raw)
    except ValueError:
        return {"result": raw}
    if isinstance(data, list):
        data = next((m for m in reversed(data)
                     if isinstance(m, dict) and m.get("type") == "result"), {})
    return data if isinstance(data, dict) else {"result": raw}


def extract_report(text):
    """Find the JSON object an agent was asked to end its reply with."""
    candidates = [m.group(1) for m in FENCE.finditer(text or "")][::-1] + [text or ""]
    for candidate in candidates:
        try:
            obj = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def denial_label(denial):
    """A short readable label for a tool call the agent CLI refused, e.g. 'Bash: rm -rf x'."""
    if not isinstance(denial, dict):
        return str(denial)[:120]
    tool_input = denial.get("tool_input") or {}
    detail = tool_input.get("command") or tool_input.get("file_path") or ""
    return f"{denial.get('tool_name', '?')}: {detail}"[:120].rstrip(": ")


class Driver:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.wf = self.root / ".workflow"
        self.tickets_path = self.wf / "tickets.json"
        if not (self.wf / "config.json").is_file() or not self.tickets_path.is_file():
            sys.exit(f"{self.root}: needs .workflow/config.json and .workflow/tickets.json")
        cfg = json.loads((self.wf / "config.json").read_text())
        unknown = sorted(set(cfg) - set(DEFAULTS))
        if unknown:
            sys.exit(f"config.json: unknown keys {unknown}; allowed: {sorted(DEFAULTS)}")
        self.cfg = {**DEFAULTS, **cfg}
        if not self.cfg["check"]:
            sys.exit("config.json: 'check' is required")
        self.tickets = json.loads(self.tickets_path.read_text())
        ids = [t["id"] for t in self.tickets]
        if len(ids) != len(set(ids)):
            sys.exit("tickets.json: duplicate ticket ids")
        for t in self.tickets:
            t.setdefault("status", "todo")
            missing = [d for d in t.get("depends_on", []) if d not in ids]
            if missing:
                sys.exit(f"tickets.json: {t['id']} depends on unknown {missing}")
        stamp, n = datetime.now().strftime("R-%Y%m%d-%H%M%S"), 1
        self.run_id = stamp
        while (self.wf / "runs" / self.run_id).exists():  # two runs started in the same second
            n += 1
            self.run_id = f"{stamp}-{n}"
        self.run_dir = self.wf / "runs" / self.run_id
        self.cost = 0.0
        self.sessions = 0
        self.checks = {}
        self.new_assumptions, self.new_decisions, self.limitations = [], [], []

    # ---- small helpers -------------------------------------------------

    def git(self, *args, check=True):
        p = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True)
        if check and p.returncode != 0:
            sys.exit(f"git {' '.join(args)} failed:\n{p.stderr.strip()}")
        return p.stdout.strip()

    def branch(self):
        return self.git("rev-parse", "--abbrev-ref", "HEAD")

    def dirty(self):
        return bool(self.git("status", "--porcelain"))

    def snapshot(self):
        return self.branch(), self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")

    def commit(self, message):
        self.git("add", "-A")
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=self.root).returncode:
            self.git("commit", "-q", "-m", message)

    def save(self):
        self.tickets_path.write_text(json.dumps(self.tickets, indent=2) + "\n")

    def emit(self, event, **fields):
        record = {"ts": now(), "run": self.run_id, "event": event, **fields}
        with open(self.wf / "events.jsonl", "a") as fh:
            fh.write(json.dumps(record) + "\n")

    def rel(self, path):
        return str(Path(path).relative_to(self.root))

    def say(self, text):
        print(text, flush=True)

    def ticket_dir(self, t):
        d = self.run_dir / t["id"]
        d.mkdir(parents=True, exist_ok=True)
        return d

    def prompt(self, step, t, **extra):
        criteria = "\n".join(f"- {c}" for c in t.get("acceptance", [])) or "- (none listed)"
        values = {
            "ticket": f"Ticket {t['id']}: {t['title']}\n\n{t.get('description', '').strip()}"
                      f"\n\nAcceptance criteria:\n{criteria}",
            "check": self.cfg["check"],
            "base": self.base,
            **extra,
        }
        parts = [(PROMPTS / "contract.md").read_text(), (PROMPTS / f"{step}.md").read_text()]
        return "\n\n".join(Template(p).substitute(values) for p in parts)

    # ---- the two things the driver runs --------------------------------

    def session(self, t, step, prompt):
        """One fresh agent session. Returns its parsed report (or None)."""
        cfg, d = self.cfg, self.ticket_dir(t)
        (d / f"{step}.prompt.md").write_text(prompt)
        reviewer = step == "review"
        cmd = [*cfg["agent_cmd"], *cfg["review_args" if reviewer else "exec_args"]]
        model = cfg["review_model" if reviewer else "exec_model"]
        if model:
            cmd += ["--model", model]
        env = {**os.environ, "WF_RUN": self.run_id, "WF_TICKET": t["id"], "WF_STEP": step}
        self.say(f"  {step:8} session ...")
        started, timed_out, code, err = time.monotonic(), False, 0, ""
        try:
            p = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd=self.root,
                               env=env, timeout=cfg["session_timeout_s"])
            raw, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            raw, timed_out = exc.stdout or "", True
            raw = raw.decode(errors="replace") if isinstance(raw, bytes) else raw
        except FileNotFoundError:
            raise Halt(f"agent command not found: {cmd[0]!r} (is it installed and on PATH?)")
        out_path = d / f"{step}.out.txt"
        out_path.write_text(raw + (f"\n--- stderr ---\n{err}" if err else ""))
        meta = parse_cli_output(raw)
        report = extract_report(meta.get("result") or "")
        cost = float(meta.get("total_cost_usd") or 0)
        self.cost += cost
        self.sessions += 1
        failed = code != 0 or bool(meta.get("is_error"))
        self.emit("session", ticket=t["id"], step=step,
                  outcome="timeout" if timed_out else "fail" if failed else "ok",
                  duration_s=round(time.monotonic() - started, 1), cost_usd=cost,
                  turns=meta.get("num_turns"), report=report is not None,
                  denied=[denial_label(d) for d in meta.get("permission_denials") or []],
                  log=self.rel(out_path))
        if timed_out:
            raise Blocked(f"The {step} session hit the {cfg['session_timeout_s']}s time limit.")
        if failed:
            raise Halt(f"the agent failed during {step} of {t['id']} (see {self.rel(out_path)})")
        return report

    def check(self, t=None):
        """Run the project's check command. This, not an agent, decides pass or fail."""
        if t is None:
            log, ticket = self.run_dir / "final-check.log", None
        else:
            n = self.checks[t["id"]] = self.checks.get(t["id"], 0) + 1
            log, ticket = self.ticket_dir(t) / f"check-{n}.log", t["id"]
        log.parent.mkdir(parents=True, exist_ok=True)
        started = time.monotonic()
        try:
            p = subprocess.run(self.cfg["check"], shell=True, cwd=self.root, capture_output=True,
                               text=True, timeout=self.cfg["check_timeout_s"])
            ok, out = p.returncode == 0, p.stdout + p.stderr
        except subprocess.TimeoutExpired:
            ok, out = False, f"check timed out after {self.cfg['check_timeout_s']}s"
        log.write_text(out)
        self.emit("check", ticket=ticket, outcome="ok" if ok else "fail",
                  duration_s=round(time.monotonic() - started, 1), log=self.rel(log))
        self.say(f"  check    {'pass' if ok else 'FAIL'}")
        return ok, tail(out), self.rel(log)

    # ---- decision queue and assumptions --------------------------------

    def append_entry(self, filename, prefix, title, lines):
        path = self.wf / filename
        text = path.read_text() if path.exists() else f"# {title}\n"
        number = max([int(n) for n in re.findall(rf"^## {prefix}-(\d+)", text, re.M)] or [0]) + 1
        entry_id = f"{prefix}-{number}"
        body = "\n".join(f"- {k}: {v}" for k, v in lines)
        path.write_text(f"{text.rstrip()}\n\n## {entry_id} ({now()[:10]})\n{body}\n")
        return entry_id

    def queue_decision(self, t, question, options, recommendation, evidence=""):
        lines = [("Blocked work", f"{t['id']} {t['title']} (branch `{t.get('branch', '-')}`)"),
                 ("Question", question), ("Options", options or "not given"),
                 ("Recommendation", recommendation or "none recorded"), ("Status", "open")]
        if evidence:
            lines.insert(4, ("Evidence", evidence))
        did = self.append_entry("pending-decisions.md", "D", "Pending decisions", lines)
        self.new_decisions.append(f"{did}: {question}")
        self.emit("decision", ticket=t["id"], tier=3, ref=did)
        return did

    def record_report(self, t, report):
        """File what the agent decided or could not decide. Returns queued decision ids."""
        report, queued = report or {}, []
        for a in report.get("assumptions") or []:
            a = a if isinstance(a, dict) else {"assumption": str(a)}
            aid = self.append_entry("assumptions.md", "A", "Assumptions", [
                ("Ticket", t["id"]), ("Assumption", a.get("assumption", "")),
                ("Why", a.get("why", "not given")),
                ("How to veto or undo", a.get("how_to_veto", "not given"))])
            self.new_assumptions.append(f"{aid} ({t['id']}): {a.get('assumption', '')}")
            self.emit("decision", ticket=t["id"], tier=2, ref=aid)
        for q in report.get("decisions_needed") or []:
            q = q if isinstance(q, dict) else {"question": str(q)}
            queued.append(self.queue_decision(t, q.get("question", ""), q.get("options"),
                                              q.get("recommendation")))
        self.limitations += [f"{t['id']}: {x}" for x in report.get("limitations") or []]
        return queued

    # ---- ticket lifecycle ----------------------------------------------

    def settle(self, t, message):
        """After a session that may edit files: stay on the ticket branch, commit the work."""
        if self.branch() != t["branch"]:
            raise Blocked("An agent session left the ticket branch.")
        self.commit(message)

    def work(self, t, step, **extra):
        """A session that writes code, followed by filing its report."""
        report = self.session(t, step, self.prompt(step, t, **extra))
        self.settle(t, f"{t['id']}: {t['title']}" if step == "execute" else f"{t['id']}: {step}")
        queued = self.record_report(t, report)
        if queued:
            raise Blocked(f"Waiting on {', '.join(queued)}.", queued=True)
        return report or {}

    def lifecycle(self, t):
        report = self.work(t, "execute")
        if report.get("status") == "blocked":
            raise Blocked("The executor could not complete the ticket: "
                          + report.get("summary", "no reason given"), advice=report)
        ok, out, log = self.check(t)

        before = self.snapshot()  # the check may leave files behind, so compare, don't expect clean
        review = self.session(t, "review", self.prompt(
            "review", t, result="passed" if ok else "FAILED", output=out or "(no output)"))
        if self.snapshot() != before:
            raise Blocked("The review session changed the repository; it must be read-only.")
        if not isinstance((review or {}).get("findings"), list):
            raise Blocked("The review session produced no usable report, so the work is unreviewed.")
        findings = [f for f in review["findings"]
                    if isinstance(f, dict) and f.get("severity") in BLOCKING]
        self.emit("review", ticket=t["id"], findings=len(review["findings"]), blocking=len(findings))
        if ok and not findings:
            return

        self.work(t, "fix", findings=json.dumps(findings, indent=2) if findings else "(none)",
                  failure="(the check passed)" if ok else out)
        ok, out, log = self.check(t)
        if ok:
            return

        advice = self.work(t, "debug", failure=out)
        ok, out, log = self.check(t)
        if not ok:
            raise Blocked("The check still fails after one fix pass and one debug pass.",
                          evidence=f"`{log}`", advice=advice)

    def run_ticket(self, t):
        tid = t["id"]
        self.say(f"{tid}: {t['title']}")
        name = f"wf/{tid}"
        if self.git("branch", "--list", name):
            name = f"{name}-{self.run_id}"
        t["branch"] = name
        self.git("checkout", "-q", "-b", name, self.base)
        self.emit("ticket_start", ticket=tid, branch=name)
        try:
            self.lifecycle(t)
        except (Blocked, Halt) as stop:
            if self.branch() == name:
                self.commit(f"{tid}: work in progress")
            self.git("checkout", "-q", self.base)
            if isinstance(stop, Halt):
                self.emit("ticket_end", ticket=tid, outcome="halted")
                self.save()
                raise
            t["status"], t["blocked_reason"] = "blocked", stop.reason
            if not stop.queued:
                self.queue_decision(
                    t, f"{tid} was not completed. {stop.reason} How should it proceed?",
                    stop.advice.get("options") or "retry with extra guidance in the ticket; "
                                                  "re-scope or split the ticket; drop it",
                    stop.advice.get("recommendation"), stop.evidence)
            self.emit("escalation", ticket=tid, reason=stop.reason)
            self.emit("ticket_end", ticket=tid, outcome="blocked")
            self.say(f"  BLOCKED  {stop.reason}")
        else:
            self.commit(f"{tid}: files left by the check")
            self.git("checkout", "-q", self.base)
            self.git("merge", "-q", "--no-ff", "-m", f"{tid}: {t['title']}", name)
            self.git("branch", "-q", "-d", name)
            t["status"] = "done"
            t.pop("blocked_reason", None)
            self.emit("ticket_end", ticket=tid, outcome="ok")
            self.say("  DONE")
        self.save()

    # ---- the run -------------------------------------------------------

    def next_ready(self):
        done = {t["id"] for t in self.tickets if t["status"] == "done"}
        return next((t for t in self.tickets if t["status"] == "todo"
                     and set(t.get("depends_on", [])) <= done), None)

    def run(self, max_tickets=None):
        if subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=self.root,
                          capture_output=True).returncode:
            sys.exit(f"{self.root}: must be a git repository with at least one commit")
        for ident in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):  # fail before paying for a session
            if subprocess.run(["git", "var", ident], cwd=self.root, capture_output=True).returncode:
                sys.exit(f"{self.root}: git cannot commit here because no identity is set; "
                         "set user.name and user.email (globally or in this repository)")
        exclude = Path(self.root, self.git("rev-parse", "--git-path", "info/exclude"))
        if ".workflow/" not in (exclude.read_text() if exclude.exists() else "").split():
            exclude.parent.mkdir(parents=True, exist_ok=True)
            with open(exclude, "a") as fh:
                fh.write("\n.workflow/\n")
        if self.dirty():
            sys.exit("working tree has uncommitted changes; commit or stash them first")
        self.base = self.branch()
        self.run_dir.mkdir(parents=True)
        self.emit("run_start", base=self.base)
        started, halted, ran = time.monotonic(), None, []
        while (t := self.next_ready()) is not None:
            if max_tickets is not None and len(ran) >= max_tickets:
                halted = f"stopped at the ticket limit ({max_tickets})"
                break
            cap = self.cfg["max_cost_usd"]
            if cap is not None and self.cost >= cap:
                halted = f"stopped at the cost cap (${cap})"
                break
            ran.append(t["id"])
            try:
                self.run_ticket(t)
            except Halt as stop:
                halted = str(stop)
                break
        handoff = self.write_handoff(ran, halted, time.monotonic() - started)
        self.emit("handoff", path=self.rel(handoff))
        self.emit("run_end", halted=halted, cost_usd=round(self.cost, 4), sessions=self.sessions)
        self.say(f"\nHandoff: {handoff}")
        if halted:
            self.say(f"Run halted: {halted}")
            return 3
        return 0 if all(t["status"] == "done" for t in self.tickets) else 2

    def write_handoff(self, ran, halted, seconds):
        ok, out, log = self.check()
        by_status = lambda s: [t for t in self.tickets if t["status"] == s]  # noqa: E731
        bullets = lambda items: "\n".join(f"- {i}" for i in items) or "- none"  # noqa: E731
        done_now = [t for t in by_status("done") if t["id"] in ran]
        journeys = [f"{t['id']} {t['title']}: {c}" for t in done_now for c in t.get("acceptance", [])]
        blocked = [f"{t['id']} {t['title']}: {t.get('blocked_reason', '')}" for t in by_status("blocked")]
        done_ids = {t["id"] for t in by_status("done")}
        waiting = [f"{t['id']} {t['title']}: waits on "
                   + ", ".join(d for d in t.get("depends_on", []) if d not in done_ids)
                   if set(t.get("depends_on", [])) - done_ids else f"{t['id']} {t['title']}: not started"
                   for t in by_status("todo")]
        text = f"""# Handoff {self.run_id}

{f"**Run halted:** {halted}" if halted else "Run finished: no ready work remains."}

## 1. How to run it
{self.cfg["run"] or "(not set: add `run` to .workflow/config.json)"}

## 2. Things to try (acceptance criteria of tickets finished in this run)
{bullets(journeys)}

## 3. Finished in this run
{bullets(f"{t['id']} {t['title']}" for t in done_now)}

## 4. Verification evidence
- `{self.cfg["check"]}` on `{self.base}` after this run: **{"pass" if ok else "FAIL"}** (`{log}`)
- Per-ticket check logs and session transcripts: `{self.rel(self.run_dir)}/`

## 5. Known limitations
{bullets(self.limitations)}

## 6. Not finished
Blocked:
{bullets(blocked)}

Not started:
{bullets(waiting)}

## 7. Assumptions made in this run (veto any in `.workflow/assumptions.md`)
{bullets(self.new_assumptions)}

## 8. Decisions waiting for you (`.workflow/pending-decisions.md`)
{bullets(self.new_decisions)}

To retry a blocked ticket: answer the decision, add any guidance to the ticket in
`.workflow/tickets.json`, set its status back to `todo`, and run again.

## Feedback
What did you try, what broke, and what surprised you?

---
{self.sessions} sessions, ${self.cost:.2f}, {seconds / 60:.1f} min. Events: `.workflow/events.jsonl`
"""
        path = self.wf / "HANDOFF.md"
        path.write_text(text)
        return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="work through the ready tickets")
    run.add_argument("project")
    run.add_argument("--max-tickets", type=int, help="stop after this many tickets")
    status = sub.add_parser("status", help="show ticket states")
    status.add_argument("project")
    args = parser.parse_args(argv)
    driver = Driver(args.project)
    if args.command == "status":
        for t in driver.tickets:
            note = f"  ({t['blocked_reason']})" if t.get("blocked_reason") else ""
            print(f"{t['status']:8} {t['id']:6} {t['title']}{note}")
        return 0
    return driver.run(args.max_tickets)


if __name__ == "__main__":
    sys.exit(main())
