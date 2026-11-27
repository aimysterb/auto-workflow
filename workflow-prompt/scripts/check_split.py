#!/usr/bin/env python3
"""Check the split is lossless.

Usage: python3 scripts/check_split.py [ROOT_DIR] [ORIGINAL_FILE]
Checks:
  1. Coverage   - the manifest's segments tile lines 1..N exactly once (no gap, no overlap)
  2. Markers    - every segment has exactly one marker in exactly the file the manifest names
  3. Round-trip - the rebuilt text matches the original (by SHA-256 stored in MANIFEST.json,
                  and byte-for-byte against ORIGINAL_FILE if given)
If you have edited the parts on purpose, check 3 will report a difference; that is expected.
"""
import hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_prompt import build, load_segments

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
man = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
ok = True
def rep(name, good, detail=""):
    global ok; ok &= bool(good); print(("PASS" if good else "FAIL"), name, detail)

N = man["source_lines"]; segs = man["segments"]
cov = [0]*(N+2)
for s in segs:
    for n in range(s["start"], s["end"]+1): cov[n] += 1
rep("1 coverage: every source line in exactly one segment", all(c == 1 for c in cov[1:N+1]), f"({N} lines, {len(segs)} segments)")

import re
MARK = re.compile(r"^<!-- seg: (\d+-\d+) -->\r?\n$")
seen = {}
for f in sorted({s["file"] for s in segs}):
    with open(root/f, encoding="utf-8", newline="") as fh:
        for line in fh:
            m = MARK.match(line)
            if m: seen.setdefault(m.group(1), []).append(f)
bad = [s["id"] for s in segs if seen.get(s["id"]) != [s["file"]]]
rep("2 markers: each segment appears once, in its manifest file", not bad and len(seen) == len(segs), f"bad={bad}" if bad else "")

_, text = build(root)
data = text.encode("utf-8")
rep("3a round-trip: rebuilt SHA-256 equals original SHA-256", hashlib.sha256(data).hexdigest() == man["source_sha256"])
if len(sys.argv) > 2:
    orig = open(sys.argv[2], "rb").read()
    rep("3b round-trip: rebuilt is byte-identical to the original file", orig == data, f"({len(orig)} bytes)")
sys.exit(0 if ok else 1)
