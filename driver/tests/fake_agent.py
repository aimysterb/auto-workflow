#!/usr/bin/env python3
"""Scripted stand-in for the agent CLI, so the driver's loop can be tested without a model.

Reads the prompt on stdin like the real CLI, then does whatever the scenario
file ($WF_FAKE_SCENARIO) says for this ticket (or stage) and step:

    {"T-1": {"execute": {"files": {"a.txt": "x"}, "delete": ["BROKEN"],
                         "report": {...}, "exit": 0, "raw": "...", "sleep": 0,
                         "linger": 30, "result": {"subtype": "..."},
                         "denials": [{"tool_name": "Bash", "tool_input": {...}}]}}}

A step the scenario does not mention succeeds with a default report. When the
driver passes --json-schema, the report comes back as `structured_output`, as
the real CLI does. `linger` leaves a background process holding stdout open.
Every call is appended to $WF_FAKE_LOG as "<ticket> <step>".
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

prompt = sys.stdin.read()
ticket, step = os.environ["WF_TICKET"], os.environ["WF_STEP"]
scenario = json.loads(Path(os.environ["WF_FAKE_SCENARIO"]).read_text())
act = scenario.get(ticket, {}).get(step, {})

with open(os.environ["WF_FAKE_LOG"], "a") as fh:
    fh.write(f"{ticket} {step}\n")
Path(os.environ["WF_FAKE_LOG"] + f".{ticket}.{step}.prompt").write_text(prompt)
Path(os.environ["WF_FAKE_LOG"] + f".{ticket}.{step}.argv").write_text(json.dumps(sys.argv[1:]))

time.sleep(act.get("sleep", 0))
for name, content in act.get("files", {}).items():
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(content)
for name in act.get("delete", []):
    Path(name).unlink(missing_ok=True)
if act.get("linger"):
    subprocess.Popen(["sleep", str(act["linger"])])  # inherits our stdout, like a dev server

DEFAULTS = {
    "review": {"findings": []},
    "intake": {"understanding": "a thing", "questions": [], "assumptions": []},
    "spec-check": {"questions": []},
    "spec-write": {"summary": "written", "assumptions": []},
    "spec-revise": {"summary": "revised", "assumptions": []},
}
if "raw" in act:
    sys.stdout.write(act["raw"])
else:
    report = act.get("report", DEFAULTS.get(step, {
        "status": "done", "summary": "ok", "assumptions": [], "decisions_needed": [],
        "limitations": []}))
    text = f"Finished {step}.\n\n```json\n{json.dumps(report)}\n```"
    out = {"type": "result", "subtype": "success", "is_error": False, "result": text,
           "total_cost_usd": 0.01, "num_turns": 3, "session_id": f"s-{ticket}-{step}",
           "permission_denials": act.get("denials", [])}
    if "--json-schema" in sys.argv:
        out["structured_output"] = report
    out.update(act.get("result", {}))
    json.dump(out, sys.stdout)
sys.stdout.flush()
sys.exit(act.get("exit", 0))
