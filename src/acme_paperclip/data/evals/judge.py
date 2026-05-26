"""
File-based judge — scores reports using local Claude Code CLI (--print mode).

Uses your existing Claude login. No API keys, no rate limits.

Usage:
    python judge.py                # score all reports
    python judge.py --file X.md    # one file
    python judge.py --since 1h     # recent files only
    python judge.py --offline      # deterministic keyword scoring (no LLM)
"""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path

import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

REPORTS_DIR = Path(os.environ.get(
    "PAPERCLIP_REPORTS_DIR",
    "C:/Users/Varun Gani/.paperclip/reports",
))
RESULTS_DIR = Path(__file__).parent / "results"
RUBRICS = yaml.safe_load(Path(__file__).with_name("rubrics.yaml").read_text())


def extract_json(text):
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return json.loads(m.group(1))
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        return json.loads(m.group(0))
    raise ValueError(f"No JSON in:\n{text[:300]}")


def judge_offline(path):
    content = path.read_text(encoding="utf-8")
    criteria = {}
    criteria["sources_section"] = 5 if re.search(r"(^|\n)#+\s*sources?\b", content, re.IGNORECASE | re.MULTILINE) else 1
    words = len(content.split())
    criteria["length"] = 5 if words > 400 else 4 if words > 200 else 3 if words > 100 else 1
    n_urls = len(re.findall(r"https?://", content))
    criteria["citations"] = min(5, 1 + n_urls)
    n_h = len(re.findall(r"^#+\s", content, re.MULTILINE))
    criteria["structure"] = min(5, max(1, n_h))
    bullets = len(re.findall(r"^\s*[-*]\s", content, re.MULTILINE))
    criteria["readability"] = min(5, 1 + bullets // 2)
    score = round(sum(criteria.values()) / len(criteria), 1)
    reasoning = f"{words} words, {n_urls} URLs, {n_h} headings, {bullets} bullets, sources section {'present' if criteria['sources_section']==5 else 'MISSING'}."
    return {"score": score, "criteria": criteria, "reasoning": reasoning}


def judge_claude(path):
    """Score via local Claude Code in --print mode."""
    content = path.read_text(encoding="utf-8")
    rubric = RUBRICS.get("writer", RUBRICS.get("default", ""))
    prompt = (
        f"You are a quality reviewer.\n\nRUBRIC:\n{rubric}\n\n"
        f"REPORT ({path.name}):\n---\n{content}\n---\n\n"
        f"Respond ONLY with this JSON (no prose, no markdown fences):\n"
        f'{{"score": <1-5>, "criteria": {{"<name>": <1-5>, ...}}, "reasoning": "<two short sentences>"}}'
    )
    # Use stdin to avoid Windows command-line length / quoting issues
    r = subprocess.run(
        'claude --print',
        input=prompt, capture_output=True, text=True, timeout=120, shell=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"claude exit {r.returncode}: {r.stderr.strip()[:300]}")
    return extract_json(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--since")
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    if not REPORTS_DIR.exists():
        sys.exit(f"Reports folder not found: {REPORTS_DIR}")

    if args.file:
        files = [REPORTS_DIR / args.file]
    else:
        files = sorted(REPORTS_DIR.glob("*.md"))
        if args.since:
            n = int(args.since[:-1]); unit = args.since[-1]
            delta = timedelta(hours=n) if unit == "h" else timedelta(days=n)
            cutoff = datetime.now() - delta
            files = [f for f in files if datetime.fromtimestamp(f.stat().st_mtime) >= cutoff]

    if not files:
        print("No matching reports.")
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    label = "OFFLINE keyword scorer" if args.offline else "local Claude Code (--print)"
    print(f"Using {label} as judge.\n")
    print(f"{'FILE':<40} SCORE  REASONING")
    print("-" * 100)
    for f in files:
        if not f.exists():
            print(f"{f.name:<40} ----   (not found)")
            continue
        try:
            v = judge_offline(f) if args.offline else judge_claude(f)
            out.append({"file": f.name, **v})
            r = v.get("reasoning", "").replace("\n", " ")[:60]
            print(f"{f.name:<40} {v.get('score','?')}/5    {r}")
        except Exception as e:
            print(f"{f.name:<40} ERR    {str(e)[:60]}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rp = RESULTS_DIR / f"judge-{stamp}.json"
    rp.write_text(json.dumps(out, indent=2))
    print(f"\nFull report: {rp}")


if __name__ == "__main__":
    main()
