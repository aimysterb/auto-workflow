#!/usr/bin/env python3
"""wf: build software from an idea with fresh agent sessions, stopping only when you are needed.

    wf new <dir> "<idea>"      start a project; runs intake and stops at its questions
    wf [status]                what the project is waiting for (run inside the project, or use -C)
    wf answer <id> yes|"..."   answer a decision ("yes" accepts the recommendation)
    wf run                     do all the work that does not need you
    wf feedback "..."          change the draft spec
    wf approve                 approve the spec

Stages: intake -> spec -> (plan: not built yet) -> build. Projects with hand-written
tickets (.workflow/tickets.json and no stage) go straight to build.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build import Builder, load_tickets, requeue_after_answer  # noqa: E402
from core import Blocked, Halt, Project, extract_report, parse_cli_output  # noqa: E402,F401
from front import WAITING, Front  # noqa: E402

FRONT_STAGES = {"intake", "intake-answers", "spec", "spec-answers", "spec-approval"}


def stage_of(project):
    stage = project.state().get("stage")
    if stage is None and (project.wf / "tickets.json").is_file():
        return "build"  # a project with hand-written tickets
    return stage


def shown(root):
    """How to refer to the project in a printed command."""
    try:
        rel = os.path.relpath(root)
    except ValueError:
        rel = str(root)
    return "" if rel == "." else f" -C {rel}"


def create(dest, idea):
    """Set up a new project directory: a git repository plus the workflow's own state."""
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"{dest} exists and is not empty; `wf new` starts a project in a new directory")
    (dest / ".workflow").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=dest, check=True)
    (dest / ".workflow/config.json").write_text(json.dumps({"max_cost_usd": 10}, indent=2) + "\n")
    (dest / ".workflow/idea.md").write_text(idea.strip() + "\n")
    Front(dest).set_stage("intake")
    return dest


def new(dest, idea):
    dest = create(dest, idea)
    if subprocess.run(["git", "var", "GIT_COMMITTER_IDENT"], cwd=dest,
                      capture_output=True).returncode:
        print(f"Created {dest}, but git has no identity there, so nothing can be committed yet.\n"
              f"Set one (`git -C {dest} config user.name \"...\"` and user.email), "
              f"then run `wf{shown(dest)} run`.")
        return 2
    print(f"Created {dest}. Running intake ...")
    code = Front(dest).run()
    print()
    status(Project(dest))
    return code


def status(project):
    stage = stage_of(project)
    c = shown(project.root)
    print(f"{project.root.name}: stage {stage or 'unknown'}")
    needs = []
    if stage == "intake-answers" and (project.wf / "understanding.md").is_file():
        needs.append(f"Check what was understood: {project.rel(project.wf / 'understanding.md')}")
    for d in project.open_decisions():
        rec = f" Recommended: {d['recommendation']}" if d.get("recommendation") else ""
        needs.append(f"{d['id']}: {d['question']}{rec}\n"
                     f"      `wf{c} answer {d['id']} yes` or `wf{c} answer {d['id']} \"...\"`")
    if stage == "spec-approval":
        needs.append(f"Read docs/SPEC.md, then `wf{c} approve`, "
                     f"or `wf{c} feedback \"what to change\"`")
    print("\nNeeds you:")
    print("\n".join(f"  - {n}" for n in needs) if needs else "  - nothing")
    tickets = load_tickets(project) or []
    if tickets:
        counts = {s: sum(t["status"] == s for t in tickets) for s in ("done", "todo", "blocked")}
        print(f"\nTickets: {counts['done']} done, {counts['todo']} to do, {counts['blocked']} blocked")
    waiting_on_person = bool(needs) or WAITING.get(stage)
    nothing_to_build = stage == "build" and not any(t["status"] == "todo" for t in tickets)
    if not waiting_on_person and not nothing_to_build and stage in FRONT_STAGES | {"build"}:
        print(f"\nNext: `wf{c} run`")
    spent = sum(e.get("cost_usd") or 0 for e in project.events() if e["event"] == "session")
    sessions = sum(1 for e in project.events() if e["event"] == "session")
    print(f"\nSpent so far: ${spent:.2f} over {sessions} sessions.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wf", description=__doc__.splitlines()[0])
    parser.add_argument("-C", dest="project", default=".", help="project directory (default: here)")
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("new", help="start a project from an idea")
    p.add_argument("dir")
    p.add_argument("idea", help="what you want built, in your own words")
    sub.add_parser("status", help="what the project is waiting for")
    p = sub.add_parser("run", help="do all the work that does not need you")
    p.add_argument("--max-tickets", type=int, help="stop after this many tickets")
    p = sub.add_parser("answer", help="answer a decision")
    p.add_argument("id")
    p.add_argument("text", help='"yes" accepts the recommendation; anything else is your answer')
    p = sub.add_parser("feedback", help="ask for changes to the draft spec")
    p.add_argument("text")
    sub.add_parser("approve", help="approve the spec")
    args = parser.parse_args(argv)

    if args.command == "new":
        return new(args.dir, args.idea)
    project = Project(args.project)
    stage = stage_of(project)
    c = shown(project.root)
    if args.command in (None, "status"):
        return status(project)
    if args.command == "run":
        if stage in FRONT_STAGES:
            return Front(args.project).run()
        if stage == "build":
            return Builder(args.project).run(args.max_tickets)
        print(f"Stage '{stage}' is not built yet.")
        return 0
    if args.command == "answer":
        d = project.answer(args.id, args.text)
        print(f"{d['id']} answered: {d['answer']}")
        requeued = requeue_after_answer(project, d)
        if requeued:
            print(f"{requeued} is back in the queue with your answer as guidance.")
        left = project.open_decisions()
        print(f"{len(left)} decision(s) still open." if left else f"No open decisions. Next: `wf{c} run`")
        return 0
    if args.command in ("feedback", "approve"):
        if stage != "spec-approval":
            sys.exit(f"`{args.command}` applies to a draft spec waiting for approval; "
                     f"this project is at stage '{stage}'")
        front = Front(args.project)
        if args.command == "approve":
            front.approve()
            print("Spec approved and committed. (The plan stage is not built yet.)")
            return 0
        try:
            front.feedback(args.text)
        except (Blocked, Halt) as stop:
            print(f"Stopped: {stop}\nThe spec is unchanged; try again.")
            return 3
        print(f"Spec revised. Read docs/SPEC.md again, then `wf{c} approve` or more feedback.")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
