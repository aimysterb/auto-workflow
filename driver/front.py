"""The front stages: from the person's idea to an approved specification.

    intake -> (person answers) -> spec: write, cold check, revise -> (person answers) ->
    revise -> (person approves)

Each step is one fresh agent session. The driver keeps the stage in .workflow/state.json,
files questions in the decision queue, commits docs/SPEC.md, and stops whenever the
person is needed.
"""
from __future__ import annotations

import json
import re
import subprocess
import time

from core import ASSUMPTIONS, QUESTIONS, Blocked, Halt, Project, now

SPEC = "docs/SPEC.md"

INTAKE_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["understanding", "questions", "assumptions"],
    "properties": {"understanding": {"type": "string"},
                   "questions": {**QUESTIONS, "maxItems": 5}, "assumptions": ASSUMPTIONS}}
WRITE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["summary", "assumptions"],
    "properties": {"summary": {"type": "string"}, "assumptions": ASSUMPTIONS}}
CHECK_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["questions"],
    "properties": {"questions": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["question", "why", "owner", "options", "recommendation"],
        "properties": {"question": {"type": "string"}, "why": {"type": "string"},
                       "owner": {"type": "string", "enum": ["user", "author"]},
                       "options": {"type": ["string", "array"], "items": {"type": "string"}},
                       "recommendation": {"type": "string"}}}}}}

READ_TOOLS = ["--allowedTools", "Read,Glob,Grep,WebSearch,WebFetch"]
CHECK_TOOLS = ["--allowedTools", "Read,Glob,Grep"]
WRITE_TOOLS = ["--permission-mode", "acceptEdits",
               "--allowedTools", "Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"]
MAX_USER_QUESTIONS = 5

# What `wf status` says each stage is waiting for.
WAITING = {
    "intake": None, "spec": None,
    "intake-answers": "answers to the intake questions",
    "spec-answers": "answers to questions about the draft spec",
    "spec-approval": "your approval of the spec",
    "plan": None,
}


def qa_text(decisions):
    lines = []
    for d in decisions:
        how = "accepted the recommendation" if d.get("accepted") else "in their words"
        lines.append(f"- {d['id']}. Q: {d['question']}\n  A ({how}): {d['answer']}")
    return "\n".join(lines) or "(none)"


class Front(Project):
    def idea(self):
        return (self.wf / "idea.md").read_text().strip()

    def answered(self, source):
        return [d for d in self.decisions() if d.get("source") == source and d["status"] != "open"]

    def agent(self, step, prompt, tools, schema, model_key):
        return self.session("spec" if step.startswith("spec") else step, step, prompt,
                            tools=tools, model=self.cfg[model_key], schema=schema)

    def readonly(self, step, prompt, tools, schema):
        before = self.snapshot()
        report = self.agent(step, prompt, tools, schema, "review_model")
        if self.snapshot() != before:
            self.discard_changes()
            raise Blocked(f"The {step} session changed files; it must be read-only. "
                          "Its changes were discarded.")
        return report

    def write_spec(self, step, message, **values):
        report = self.agent(step, self.render(step, idea=self.idea(), **values),
                            WRITE_TOOLS, WRITE_SCHEMA, "exec_model")
        stray = [p for p in self.changed_paths() if p != SPEC]
        if stray:
            self.discard_changes()
            raise Blocked(f"The {step} session changed files other than {SPEC} "
                          f"({', '.join(stray[:5])}); all its changes were discarded.")
        if not (self.root / SPEC).is_file():
            raise Blocked(f"The {step} session did not write {SPEC}.")
        self.commit(message)
        self.record_assumptions("spec", report)
        return report or {}

    # ---- the stages ------------------------------------------------------

    def intake(self):
        report = self.readonly("intake", self.render("intake", idea=self.idea()),
                               READ_TOOLS, INTAKE_SCHEMA)
        if not isinstance(report, dict) or not isinstance(report.get("questions"), list):
            raise Blocked("The intake session returned no usable report.")
        self.record_assumptions("intake", report)
        (self.wf / "intake.json").write_text(json.dumps(report, indent=2) + "\n")
        (self.wf / "understanding.md").write_text(
            f"# What the intake step understood\n\n{report.get('understanding', '').strip()}\n")
        for q in report["questions"][:MAX_USER_QUESTIONS]:
            self.queue_decision(q["question"], source="intake", options=q.get("options"),
                                recommendation=q.get("recommendation"))
        self.set_stage("intake-answers")

    def spec(self):
        intake = json.loads((self.wf / "intake.json").read_text())
        assumptions = "\n".join(f"- {a['assumption']} (why: {a['why']})"
                                for a in intake.get("assumptions", [])) or "(none)"
        self.write_spec("spec-write", "Spec: first draft",
                        answers=qa_text(self.answered("intake")), assumptions=assumptions)
        report = self.readonly("spec-check", self.render("spec-check", idea=self.idea()),
                               CHECK_TOOLS, CHECK_SCHEMA)
        if not isinstance(report, dict) or not isinstance(report.get("questions"), list):
            raise Blocked("The spec-check session returned no usable report, "
                          "so the draft spec is unchecked.")
        questions = [q for q in report["questions"] if isinstance(q, dict)]
        author = [q for q in questions if q.get("owner") != "user"]
        user = [q for q in questions if q.get("owner") == "user"][:MAX_USER_QUESTIONS]
        self.emit("spec_check", author=len(author), user=len(user))
        if author:
            items = "\n".join(f"- Q: {q['question']}\n  Why it matters: {q.get('why', '')}\n"
                              f"  Recommendation: {q.get('recommendation', '')}" for q in author)
            self.write_spec("spec-revise", "Spec: settle the reviewer's questions",
                            inputs=f"Questions from a cold reader of the draft, for you to settle:\n\n{items}")
        for q in user:
            self.queue_decision(q["question"], source="spec", why=q.get("why"),
                                options=q.get("options"), recommendation=q.get("recommendation"))
        self.set_stage("spec-answers" if user else "spec-approval")

    def apply_answers(self):
        answers = [d for d in self.answered("spec") if not d.get("applied")]
        if answers:
            self.write_spec("spec-revise", "Spec: apply your answers",
                            inputs="The person's answers to questions about the draft:\n\n"
                                   + qa_text(answers))
            items = self.decisions()
            for d in items:
                if d["id"] in {a["id"] for a in answers}:
                    d["applied"] = True
            self.save_decisions(items)
        self.set_stage("spec-approval")

    def feedback(self, text):
        """The person's notes on the draft spec, applied by one revise session."""
        self.preflight()
        self.base = self.branch()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.emit("run_start", base=self.base, stage="spec-feedback")
        self.write_spec("spec-revise", "Spec: apply your feedback",
                        inputs=f"Feedback from the person on the draft, word for word:\n\n<feedback>\n{text}\n</feedback>")
        self.emit("run_end", cost_usd=round(self.cost, 4), sessions=self.sessions)

    def approve(self):
        path = self.root / SPEC
        ident = self.git("var", "GIT_AUTHOR_IDENT", check=False)  # "Name <email> time zone"
        name = ident.split(" <")[0] if " <" in ident else "the owner"
        text, n = re.subn(r"^Status: .*$", f"Status: approved {now()[:10]} by {name}",
                          path.read_text(), count=1, flags=re.M)
        if not n:
            text = f"Status: approved {now()[:10]} by {name}\n\n{text}"
        path.write_text(text)
        self.commit("Spec: approved")
        self.emit("approval", what="spec")
        self.set_stage("plan")

    def run(self):
        """Advance through the front stages until the person is needed."""
        if self.git("rev-parse", "--verify", "-q", "HEAD", check=False) == "" and not subprocess.run(
                ["git", "var", "GIT_COMMITTER_IDENT"], cwd=self.root, capture_output=True).returncode:
            self.git("commit", "-q", "--allow-empty", "-m", "Start project")  # a brand-new project
        self.preflight()
        self.base = self.branch()
        self.run_dir.mkdir(parents=True)
        self.emit("run_start", base=self.base, stage=self.state().get("stage"))
        started, halted, code = time.monotonic(), None, 2
        try:
            while True:
                stage = self.state().get("stage")
                if stage == "intake":
                    self.intake()
                elif stage == "intake-answers":
                    if self.open_decisions("intake"):
                        break
                    self.set_stage("spec")
                elif stage == "spec":
                    self.spec()
                elif stage == "spec-answers":
                    if self.open_decisions("spec"):
                        break
                    self.apply_answers()
                elif stage == "spec-approval":
                    break
                else:
                    self.say(f"Stage '{stage}' is not built yet.")
                    code = 0
                    break
        except (Blocked, Halt) as stop:
            halted, code = str(stop), 3
            self.emit("escalation", reason=halted)
        self.emit("run_end", halted=halted, cost_usd=round(self.cost, 4), sessions=self.sessions,
                  duration_s=round(time.monotonic() - started, 1))
        if halted:
            self.say(f"Stopped: {halted}\nFix the cause or simply run again to retry this step.")
        return code
