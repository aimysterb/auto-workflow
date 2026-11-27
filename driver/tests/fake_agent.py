#!/usr/bin/env python3
"""Scripted stand-in for the agent CLI, so the driver's loop can be tested without a model.

Reads the prompt on stdin like the real CLI, then does whatever the scenario
file ($WF_FAKE_SCENARIO) says for this ticket and step:

    {"T-1": {"execute": {"files": {"a.txt": "x"}, "delete": ["BROKEN"],
                         "report": {...}, "exit": 0, "raw": "...", "sleep": 0,
                         "denials": [{"tool_name": "Bash", "tool_input": {...}}]}}}

A step the scenario does not mention succeeds with an empty report. Every call
is appended to $WF_FAKE_LOG as "<ticket> <step>".
"""
import json
import os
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

time.sleep(act.get("sleep", 0))
for name, content in act.get("files", {}).items():
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(content)
for name in act.get("delete", []):
    Path(name).unlink(missing_ok=True)

if "raw" in act:
    sys.stdout.write(act["raw"])
else:
    default = {"findings": []} if step == "review" else {"status": "done", "summary": "ok"}
    report = act.get("report", default)
    text = f"Finished {step}.\n\n```json\n{json.dumps(report)}\n```"
    json.dump({"type": "result", "is_error": False, "result": text,
               "total_cost_usd": 0.01, "num_turns": 3,
               "permission_denials": act.get("denials", [])}, sys.stdout)
sys.exit(act.get("exit", 0))
