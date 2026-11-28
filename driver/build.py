"""The build stage: work through tickets, each in fresh agent sessions.

Per ticket, at most four sessions:

    execute -> check -> review -> [fix -> check -> [debug -> check]] -> DONE | BLOCKED

A blocked ticket is parked with an entry in the decision queue and the run moves on to
whatever does not depend on it. Answering its decisions puts it back in the queue.
"""
from __future__ import annotations

import json
import sys
import time

from core import REVIEW_SCHEMA, WORK_SCHEMA, Blocked, Halt, Project, run_proc, tail

BLOCKING = ("critical", "major")


def load_tickets(project):
    path = project.wf / "tickets.json"
    if not path.is_file():
        return None
    tickets = json.loads(path.read_text())
    ids = [t["id"] for t in tickets]
    if len(ids) != len(set(ids)):
        sys.exit("tickets.json: duplicate ticket ids")
    for t in tickets:
        t.setdefault("status", "todo")
        missing = [d for d in t.get("depends_on", []) if d not in ids]
        if missing:
            sys.exit(f"tickets.json: {t['id']} depends on unknown {missing}")
    return tickets


def save_tickets(project, tickets):
    (project.wf / "tickets.json").write_text(json.dumps(tickets, indent=2) + "\n")


def requeue_after_answer(project, decision):
    """If an answered decision was the last one holding a blocked ticket, queue it again
    with the answer as guidance. Returns the ticket id, or None."""
    tid = decision.get("ticket")
    tickets = load_tickets(project) if tid else None
    t = next((x for x in tickets or [] if x["id"] == tid), None)
    if t is None:
        return None
    t.setdefault("guidance", []).append(
        f"{decision['id']}: {decision['question']} Answer: {decision['answer']}")
    still_open = [d for d in project.open_decisions() if d.get("ticket") == tid]
    if t["status"] == "blocked" and not still_open:
        t["status"] = "todo"
        t.pop("blocked_reason", None)
        project.emit("requeue", ticket=tid, ref=decision["id"])
    save_tickets(project, tickets)
    return tid if t["status"] == "todo" else None


class Builder(Project):
    def __init__(self, root):
        super().__init__(root)
        self.tickets = load_tickets(self)
        if self.tickets is None:
            sys.exit(f"{self.root}: no .workflow/tickets.json yet; nothing to build")
        if not self.cfg["check"]:
            sys.exit("config.json: 'check' is required to build")
        self.checks = {}

    def save(self):
        save_tickets(self, self.tickets)

    def ticket_text(self, t):
        criteria = "\n".join(f"- {c}" for c in t.get("acceptance", [])) or "- (none listed)"
        text = (f"Ticket {t['id']}: {t['title']}\n\n{t.get('description', '').strip()}"
                f"\n\nAcceptance criteria:\n{criteria}")
        if t.get("guidance"):
            text += "\n\nGuidance from the person who owns this project (it overrides the above):\n"
            text += "\n".join(f"- {g}" for g in t["guidance"])
        return text

    def prompt(self, step, t, **extra):
        return self.render(step, ticket=self.ticket_text(t), **extra)

    # ---- the two things the driver runs --------------------------------

    def agent(self, t, step, prompt):
        reviewer = step == "review"
        return self.session(t["id"], step, prompt,
                            tools=self.cfg["review_args" if reviewer else "exec_args"],
                            model=self.cfg["review_model" if reviewer else "exec_model"],
                            schema=REVIEW_SCHEMA if reviewer else WORK_SCHEMA)

    def check(self, t=None):
        """Run the project's check command. This, not an agent, decides pass or fail."""
        if t is None:
            log, ticket = self.run_dir / "final-check.log", None
        else:
            n = self.checks[t["id"]] = self.checks.get(t["id"], 0) + 1
            log, ticket = self.run_dir / t["id"] / f"check-{n}.log", t["id"]
        log.parent.mkdir(parents=True, exist_ok=True)
        started = time.monotonic()
        code, out, err, how = run_proc(self.cfg["check"], shell=True, cwd=self.root,
                                       timeout=self.cfg["check_timeout_s"])
        ok, out = code == 0, out + err
        if how == "timeout":
            out += f"\ncheck timed out after {self.cfg['check_timeout_s']}s"
        log.write_text(out)
        self.emit("check", ticket=ticket, outcome="ok" if ok else "fail",
                  duration_s=round(time.monotonic() - started, 1), log=self.rel(log))
        self.say(f"  check       {'pass' if ok else 'FAIL'}")
        return ok, tail(out), self.rel(log)

    # ---- reports -------------------------------------------------------

    def record_report(self, t, report):
        """File what the agent decided or could not decide. Returns queued decision ids."""
        report, queued = report or {}, []
        self.record_assumptions(t["id"], report)
        for q in report.get("decisions_needed") or []:
            q = q if isinstance(q, dict) else {"question": str(q)}
            queued.append(self.queue_decision(q.get("question", ""), source="tier3", ticket=t["id"],
                                              options=q.get("options"),
                                              recommendation=q.get("recommendation")))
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
        report = self.agent(t, step, self.prompt(step, t, **extra))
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
        review = self.agent(t, "review", self.prompt(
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
                    f"{tid} ({t['title']}) was not completed. {stop.reason} How should it proceed?",
                    source="blocked", ticket=tid, evidence=stop.evidence or None,
                    options=stop.advice.get("options") or "retry with extra guidance (your answer "
                            "is passed to the next attempt); re-scope or split the ticket; drop it",
                    recommendation=stop.advice.get("recommendation"))
            self.emit("escalation", ticket=tid, reason=stop.reason)
            self.emit("ticket_end", ticket=tid, outcome="blocked")
            self.say(f"  BLOCKED     {stop.reason}")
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
        self.preflight()
        self.base = self.branch()
        self.run_dir.mkdir(parents=True)
        self.emit("run_start", base=self.base, stage="build")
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

## 8. Decisions waiting for you (`.workflow/DECISIONS.md`)
{bullets(self.new_decisions)}

Answer each with `wf answer <id> yes` (accept the recommendation) or `wf answer <id> "your words"`.
A blocked ticket goes back into the queue once its decisions are answered; then run again.

## Feedback
What did you try, what broke, and what surprised you?

---
{self.sessions} sessions, ${self.cost:.2f}, {seconds / 60:.1f} min. Events: `.workflow/events.jsonl`
"""
        path = self.wf / "HANDOFF.md"
        path.write_text(text)
        return path
