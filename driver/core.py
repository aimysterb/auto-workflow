"""Shared machinery: project files, config, git, agent sessions, events, decisions.

Everything here is owned by the driver, never by an agent. Agents only ever see a
prompt and return a structured report; the driver decides what happens next.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from string import Template

PROMPTS = Path(__file__).resolve().parent / "prompts"

DEFAULTS = {
    "check": None,  # shell command that exits 0 when the project is healthy; needed to build
    "run": "",  # how a person runs the result; shown in the handoff
    "agent_cmd": ["claude", "-p", "--output-format", "json"],
    "isolate": True,  # sessions ignore the user's own settings and MCP servers
    "effort": "high",
    "exec_args": ["--permission-mode", "acceptEdits",
                  "--allowedTools", "Bash,Read,Edit,Write,Glob,Grep"],
    "review_args": ["--allowedTools",
                    "Read,Glob,Grep,Bash(git diff:*),Bash(git log:*),Bash(git show:*)"],
    "exec_model": None,
    "review_model": None,
    "session_timeout_s": 1800,
    "session_max_usd": None,  # per-session cap passed to the CLI (it is checked after each turn)
    "check_timeout_s": 600,
    "max_cost_usd": None,  # per-run cap, checked before each session
}
ISOLATION = ["--strict-mcp-config", "--setting-sources", "project,local"]
LINGER_GRACE_S = 10  # a session that exited but left processes holding its output is cut off after this
FENCE = re.compile(r"```(?:json)?\s*\n(.*?)\n\s*```", re.S)


class Halt(Exception):
    """The run cannot continue (the agent itself is unavailable, or a cap was reached)."""


class Blocked(Exception):
    """This piece of work cannot be finished; park it and carry on with others."""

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
    """Fallback when no structured output came back: the last JSON object in the reply."""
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


def kill_group(proc):
    """Stop a process and everything it started (it runs in its own process group):
    SIGTERM, up to 3 s for the leader to exit, then SIGKILL for whatever is left."""
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return  # nothing left in the group
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_proc(cmd, *, cwd, timeout, input=None, env=None, shell=False):
    """Run a command in its own process group so nothing it starts can outlive it.

    Returns (exit code or None, stdout, stderr, how) where how is "ok", "timeout", or
    "lingered" (it exited, but processes it left behind held its output open).
    """
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, shell=shell, text=True,
                            stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    deadline, exited_at, how = time.monotonic() + timeout, None, "ok"
    pending = input
    while True:
        try:
            out, err = proc.communicate(pending, timeout=1)
            break
        except subprocess.TimeoutExpired:
            pending = None  # input is only sent once
            moment = time.monotonic()
            if proc.poll() is not None:
                exited_at = exited_at or moment
                if moment - exited_at >= LINGER_GRACE_S:
                    how = "lingered"
            elif moment >= deadline:
                how = "timeout"
            if how != "ok":
                kill_group(proc)
                out, err = proc.communicate()
                break
    kill_group(proc)  # sweep anything still running in the group
    return (None if how == "timeout" else proc.returncode), out or "", err or "", how


class Project:
    """A target project: its .workflow/ state, config, git and agent sessions."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.wf = self.root / ".workflow"
        if not (self.wf / "config.json").is_file():
            sys.exit(f"{self.root}: not a workflow project (no .workflow/config.json); "
                     "start one with `wf new`")
        cfg = json.loads((self.wf / "config.json").read_text())
        unknown = sorted(set(cfg) - set(DEFAULTS))
        if unknown:
            sys.exit(f"config.json: unknown keys {unknown}; allowed: {sorted(DEFAULTS)}")
        self.cfg = {**DEFAULTS, **cfg}
        stamp, n = datetime.now().strftime("R-%Y%m%d-%H%M%S"), 1
        self.run_id = stamp
        while (self.wf / "runs" / self.run_id).exists():  # two runs started in the same second
            n += 1
            self.run_id = f"{stamp}-{n}"
        self.run_dir = self.wf / "runs" / self.run_id
        self.cost = 0.0
        self.sessions = 0
        self.base = None
        self.new_assumptions, self.new_decisions, self.limitations = [], [], []

    # ---- small helpers -------------------------------------------------

    def git(self, *args, check=True):
        p = subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                           cwd=self.root, capture_output=True, text=True,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        if check and p.returncode != 0:
            sys.exit(f"git {' '.join(args)} failed:\n{p.stderr.strip()}")
        return p.stdout.strip()

    def branch(self):
        return self.git("rev-parse", "--abbrev-ref", "HEAD")

    def dirty(self):
        return bool(self.git("status", "--porcelain"))

    def snapshot(self):
        return self.branch(), self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")

    def changed_paths(self):
        """Paths changed in the working tree since the last commit (including new files)."""
        changed = self.git("diff", "--name-only", "HEAD").splitlines()
        new = self.git("ls-files", "--others", "--exclude-standard").splitlines()
        return sorted(set(changed + new) - {""})

    def discard_changes(self):
        self.git("reset", "-q", "--hard")
        self.git("clean", "-q", "-fd")  # .workflow/ is excluded, so it survives

    def commit(self, message):
        self.git("add", "-A")
        if self.git("diff", "--cached", "--name-only"):
            self.git("commit", "-q", "-m", message)
            return True
        return False

    def emit(self, event, **fields):
        record = {"ts": now(), "run": self.run_id, "event": event, **fields}
        with open(self.wf / "events.jsonl", "a") as fh:
            fh.write(json.dumps(record) + "\n")

    def events(self):
        path = self.wf / "events.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def rel(self, path):
        return str(Path(path).relative_to(self.root))

    def say(self, text):
        print(text, flush=True)

    def preflight(self):
        """Fail before paying for any session if git cannot do its part."""
        if subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=self.root,
                          capture_output=True).returncode:
            sys.exit(f"{self.root}: must be a git repository with at least one commit")
        for ident in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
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

    # ---- stage state -----------------------------------------------------

    def state(self):
        path = self.wf / "state.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def set_stage(self, stage):
        state = self.state()
        previous = state.get("stage")
        state["stage"] = stage
        (self.wf / "state.json").write_text(json.dumps(state, indent=2) + "\n")
        self.emit("stage", stage=stage, previous=previous)

    # ---- prompts and sessions ---------------------------------------------

    def render(self, step, **values):
        values = {"check": self.cfg["check"] or "(none yet)", "base": self.base or "main", **values}
        parts = [(PROMPTS / "contract.md").read_text(), (PROMPTS / f"{step}.md").read_text()]
        return "\n\n".join(Template(p).substitute(values) for p in parts)

    def session(self, label, step, prompt, *, tools, model=None, schema=None):
        """One fresh agent session. Returns its structured report (or None).

        `label` names the piece of work (a ticket id, or a stage such as "spec") and decides
        where the prompt and transcript are kept.
        """
        cfg = self.cfg
        cap = cfg["max_cost_usd"]
        if cap is not None and self.cost >= cap:
            raise Halt(f"stopped at the cost cap (${cap})")
        d = self.run_dir / label
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{step}.prompt.md").write_text(prompt)
        cmd = [*cfg["agent_cmd"], *tools]
        if cfg["isolate"]:
            cmd += ISOLATION
        if cfg["effort"]:
            cmd += ["--effort", cfg["effort"]]
        if model:
            cmd += ["--model", model]
        if cfg["session_max_usd"] is not None:
            cmd += ["--max-budget-usd", str(cfg["session_max_usd"])]
        if schema:
            cmd += ["--json-schema", json.dumps(schema)]
        env = {**os.environ, "WF_RUN": self.run_id, "WF_TICKET": label, "WF_STEP": step}
        self.say(f"  {step:11} session ...")
        started = time.monotonic()
        try:
            code, raw, err, how = run_proc(cmd, cwd=self.root, timeout=cfg["session_timeout_s"],
                                           input=prompt, env=env)
        except FileNotFoundError:
            raise Halt(f"agent command not found: {cmd[0]!r} (is it installed and on PATH?)")
        out_path = d / f"{step}.out.txt"
        out_path.write_text(raw + (f"\n--- stderr ---\n{err}" if err else ""))
        meta = parse_cli_output(raw)
        report = meta.get("structured_output")
        if not isinstance(report, dict):
            report = extract_report(meta.get("result") or "")
        cost = float(meta.get("total_cost_usd") or 0)
        self.cost += cost
        self.sessions += 1
        over_budget = meta.get("subtype") == "error_max_budget_usd"
        failed = code != 0 or bool(meta.get("is_error"))
        outcome = ("timeout" if how == "timeout" else "over_budget" if over_budget
                   else "fail" if failed else "ok")
        self.emit("session", ticket=label, step=step, outcome=outcome,
                  duration_s=round(time.monotonic() - started, 1), cost_usd=cost,
                  turns=meta.get("num_turns"), report=report is not None,
                  denied=[denial_label(x) for x in meta.get("permission_denials") or []],
                  lingered=how == "lingered", session_id=meta.get("session_id"),
                  log=self.rel(out_path))
        if how == "timeout":
            raise Blocked(f"The {step} session hit the {cfg['session_timeout_s']}s time limit.")
        if over_budget:
            raise Blocked(f"The {step} session hit its ${cfg['session_max_usd']} cost limit.")
        if failed:
            raise Halt(f"the agent failed during {step} of {label} (see {self.rel(out_path)})")
        return report

    # ---- decisions and assumptions ---------------------------------------

    def decisions(self):
        path = self.wf / "decisions.json"
        return json.loads(path.read_text()) if path.exists() else []

    def save_decisions(self, items):
        (self.wf / "decisions.json").write_text(json.dumps(items, indent=2) + "\n")
        self.render_decisions(items)

    def render_decisions(self, items):
        """DECISIONS.md: the readable view. decisions.json is the source of truth."""
        open_items = [d for d in items if d["status"] == "open"]
        lines = ["# Decisions", "",
                 f"{len(open_items)} waiting for you. Answer with `wf answer <id> yes` to accept the "
                 "recommendation, or `wf answer <id> \"your own words\"`.", ""]
        for d in open_items + [d for d in items if d["status"] != "open"]:
            lines += [f"## {d['id']} ({d['status']})", f"- Question: {d['question']}"]
            if d.get("why"):
                lines.append(f"- Why it matters: {d['why']}")
            if d.get("ticket"):
                lines.append(f"- Blocked work: {d['ticket']}")
            options = d.get("options")
            if isinstance(options, list):
                lines += ["- Options:"] + [f"  - {o}" for o in options]
            elif options:
                lines.append(f"- Options: {options}")
            lines.append(f"- Recommendation: {d.get('recommendation') or 'none recorded'}")
            if d.get("evidence"):
                lines.append(f"- Evidence: {d['evidence']}")
            if d["status"] != "open":
                how = "accepted the recommendation" if d.get("accepted") else "in your words"
                lines.append(f"- Answer ({how}, {d.get('answered_at', '')[:10]}): {d['answer']}")
            lines.append("")
        (self.wf / "DECISIONS.md").write_text("\n".join(lines))

    def queue_decision(self, question, *, source, options=None, recommendation=None, why=None,
                       ticket=None, evidence=None):
        items = self.decisions()
        number = max([int(d["id"].split("-")[1]) for d in items] or [0]) + 1
        entry = {"id": f"D-{number}", "created": now(), "source": source, "status": "open",
                 "question": question, "why": why, "options": options,
                 "recommendation": recommendation, "ticket": ticket, "evidence": evidence}
        items.append({k: v for k, v in entry.items() if v is not None})
        self.save_decisions(items)
        self.new_decisions.append(f"{entry['id']}: {question}")
        self.emit("decision", ticket=ticket, tier=3, ref=entry["id"], source=source)
        return entry["id"]

    def open_decisions(self, source=None):
        return [d for d in self.decisions() if d["status"] == "open"
                and (source is None or d.get("source") == source)]

    def answer(self, did, text):
        """Record the person's answer. 'yes' accepts the recommendation."""
        items = self.decisions()
        match = next((d for d in items if d["id"].upper() == did.upper()), None)
        if match is None:
            sys.exit(f"no decision {did}; open ones: "
                     + (", ".join(d["id"] for d in items if d["status"] == "open") or "none"))
        accepted = text.strip().lower() in ("y", "yes", "ok", "accept")
        if accepted and not match.get("recommendation"):
            sys.exit(f"{match['id']} has no recommendation to accept; answer in your own words")
        match.update(status="answered", accepted=accepted, answered_at=now(),
                     answer=match["recommendation"] if accepted else text.strip())
        self.save_decisions(items)
        self.emit("answer", ref=match["id"], accepted=accepted)
        return match

    def record_assumptions(self, label, report):
        for a in (report or {}).get("assumptions") or []:
            a = a if isinstance(a, dict) else {"assumption": str(a)}
            aid = self.append_entry("assumptions.md", "A", "Assumptions", [
                ("Ticket", label), ("Assumption", a.get("assumption", "")),
                ("Why", a.get("why", "not given")),
                ("How to veto or undo", a.get("how_to_veto", "not given"))])
            self.new_assumptions.append(f"{aid} ({label}): {a.get('assumption', '')}")
            self.emit("decision", ticket=label, tier=2, ref=aid)

    def append_entry(self, filename, prefix, title, lines):
        path = self.wf / filename
        text = path.read_text() if path.exists() else f"# {title}\n"
        number = max([int(n) for n in re.findall(rf"^## {prefix}-(\d+)", text, re.M)] or [0]) + 1
        entry_id = f"{prefix}-{number}"
        body = "\n".join(f"- {k}: {v}" for k, v in lines)
        path.write_text(f"{text.rstrip()}\n\n## {entry_id} ({now()[:10]})\n{body}\n")
        return entry_id


# Report schemas the agent CLI enforces (--json-schema).
_STR = {"type": "string"}
_STRS = {"type": "array", "items": _STR}
ASSUMPTIONS = {"type": "array", "items": {
    "type": "object", "additionalProperties": False,
    "required": ["assumption", "why", "how_to_veto"],
    "properties": {"assumption": _STR, "why": _STR, "how_to_veto": _STR}}}
QUESTIONS = {"type": "array", "items": {
    "type": "object", "additionalProperties": False,
    "required": ["question", "options", "recommendation"],
    "properties": {"question": _STR, "options": {"type": ["string", "array"], "items": _STR},
                   "recommendation": _STR}}}
WORK_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["status", "summary", "assumptions", "decisions_needed", "limitations"],
    "properties": {"status": {"type": "string", "enum": ["done", "blocked"]}, "summary": _STR,
                   "options": _STR, "recommendation": _STR, "assumptions": ASSUMPTIONS,
                   "decisions_needed": QUESTIONS, "limitations": _STRS}}
REVIEW_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["findings"],
    "properties": {"findings": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["severity", "file", "summary", "expected"],
        "properties": {"severity": {"type": "string", "enum": ["critical", "major", "minor"]},
                       "file": _STR, "summary": _STR, "expected": _STR}}}}}
