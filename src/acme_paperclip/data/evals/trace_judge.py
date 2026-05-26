"""
Trace judge — scores agent process/reasoning from JSONL trace files.

Reads .paperclip/traces/*.jsonl and scores each trace on:
  - completeness     (did they log every step?)
  - tool_diversity   (did they use multiple MCPs as expected?)
  - reasoning_depth  (is the reasoning field non-trivial?)
  - status_coherence (did the trace end with status=done?)
  - latency          (total time from first to last event)

No API needed — deterministic, runs in milliseconds.

Usage:
    python trace_judge.py
    python trace_judge.py --issue <id>
"""
from __future__ import annotations
import argparse, json, os, sys
from datetime import datetime
from pathlib import Path

TRACES_DIR = Path(os.environ.get(
    "PAPERCLIP_TRACES_DIR",
    "C:/Users/Varun Gani/.paperclip/traces",
))
RESULTS_DIR = Path(__file__).parent / "results"


def score_trace(path):
    events = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    if not events:
        return None

    criteria = {}

    # 1. Completeness — at least 3 steps logged
    criteria["completeness"] = 5 if len(events) >= 5 else \
                               4 if len(events) >= 3 else \
                               2 if len(events) >= 2 else 1

    # 2. Tool diversity
    tools = set()
    for e in events:
        for t in (e.get("tools_used") or []):
            tools.add(t)
    criteria["tool_diversity"] = min(5, len(tools))

    # 3. Reasoning depth — average chars per reasoning field
    reasons = [e.get("reasoning", "") for e in events if e.get("reasoning")]
    avg_len = sum(len(r) for r in reasons) / max(1, len(reasons))
    criteria["reasoning_depth"] = 5 if avg_len > 80 else \
                                   4 if avg_len > 40 else \
                                   3 if avg_len > 15 else \
                                   2 if avg_len > 0 else 1

    # 4. Status coherence — final status is "done"
    last_status = events[-1].get("status", "")
    criteria["status_coherence"] = 5 if last_status == "done" else \
                                    3 if last_status == "in_progress" else \
                                    2 if last_status == "blocked" else 1

    # 5. Latency band — total seconds first→last
    if len(events) >= 2:
        secs = events[-1]["ts"] - events[0]["ts"]
        criteria["latency"] = 5 if 10 < secs < 600 else \
                              4 if secs < 1800 else \
                              3 if secs < 7200 else 2
    else:
        criteria["latency"] = 3

    score = round(sum(criteria.values()) / len(criteria), 1)
    reasoning = (
        f"{len(events)} events, {len(tools)} distinct tools "
        f"({', '.join(sorted(tools)) or 'none'}), "
        f"avg reasoning {int(avg_len)} chars, final status={last_status}."
    )
    return {"score": score, "criteria": criteria, "reasoning": reasoning,
            "events": len(events), "tools": sorted(tools)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", help="score one specific issue trace")
    args = ap.parse_args()

    if not TRACES_DIR.exists():
        sys.exit(f"Traces folder not found: {TRACES_DIR}")

    if args.issue:
        files = [TRACES_DIR / f"{args.issue}.jsonl"]
    else:
        files = sorted(TRACES_DIR.glob("*.jsonl"))

    if not files:
        print("(no trace files yet)")
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    print(f"{'TRACE':<45} SCORE  WHY")
    print("-" * 110)
    for f in files:
        if not f.exists():
            print(f"{f.name:<45} ----   (not found)")
            continue
        v = score_trace(f)
        if v is None:
            print(f"{f.name:<45} ----   (empty)")
            continue
        out.append({"file": f.name, **v})
        why = v["reasoning"][:70]
        print(f"{f.name:<45} {v['score']}/5    {why}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rp = RESULTS_DIR / f"trace-judge-{stamp}.json"
    rp.write_text(json.dumps(out, indent=2))
    print(f"\nFull report: {rp}")


if __name__ == "__main__":
    main()
