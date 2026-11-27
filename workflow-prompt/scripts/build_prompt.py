#!/usr/bin/env python3
"""Rebuild the single-file Master Prompt from the split files.

Usage: python3 scripts/build_prompt.py [ROOT_DIR] [OUT_FILE]
  ROOT_DIR defaults to the folder that contains scripts/; OUT_FILE defaults to PROMPT.full.md

How it works: MANIFEST.json lists the segments in original order. Each part file holds one or more
segments, each introduced by a marker line '<!-- seg: START-END -->'. Everything before the first
marker (the added header comment) is dropped; each segment's text is copied verbatim.
Edit inside a segment freely; keep the marker lines.
"""
import json, re, sys, pathlib

MARK = re.compile(r"^<!-- seg: (\d+-\d+) -->\r?\n$")

def load_segments(root):
    man = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    chunks = {}
    for f in sorted({s["file"] for s in man["segments"]}):
        cur = None
        with open(root / f, encoding="utf-8", newline="") as fh:
            for line in fh:
                m = MARK.match(line)
                if m:
                    cur = m.group(1)
                    if cur in chunks: raise SystemExit(f"duplicate segment {cur} in {f}")
                    chunks[cur] = []
                elif cur is not None:
                    chunks[cur].append(line)
    return man, {k: "".join(v) for k, v in chunks.items()}

def build(root):
    man, chunks = load_segments(root)
    ids = [s["id"] for s in man["segments"]]
    missing = [i for i in ids if i not in chunks]
    extra = [i for i in chunks if i not in ids]
    if missing or extra: raise SystemExit(f"manifest mismatch: missing={missing} extra={extra}")
    return man, "".join(chunks[i] for i in ids)

if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else root / "PROMPT.full.md"
    man, text = build(root)
    with open(out, "w", encoding="utf-8", newline="") as fh: fh.write(text)
    print(f"wrote {out} ({len(text.splitlines())} lines)")
