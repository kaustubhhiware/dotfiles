#!/usr/bin/env python3
"""Record the PR body that describe-pr wrote, then compare it with the body the user kept.

Usage:
  drafts.py record <owner/repo> <pr_number> <body_file> <before_file>   save the body that was applied
  drafts.py compare <record_file>                                        show what the user changed since
  drafts.py due                                                          JSON list of closed PRs with edits to learn from
  drafts.py mark-processed <record_file>                                 mark a record as learned from
  drafts.py list                                                         list the records and their status

`body_file` is the body that the skill applied. `before_file` is the live body that the skill read
before it wrote. One record holds one PR. When the skill runs again, `record` compares `before_file`
with the last draft, and keeps that pair, so edits made between two runs are not lost.

`due` is read by the nightly skill-learn job. It skips a PR that is still open or was closed less than
SETTLE_SECONDS ago. It marks a record as processed when there is nothing to learn.
The collapsible "Review notes" block is cut from every body before the comparison, because the skill
regenerates it and the user does not edit it.
"""
import difflib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DRAFTS_DIR = Path(__file__).resolve().parent.parent / "drafts"
STATE_OPEN = "OPEN"
SETTLE_SECONDS = int(os.environ.get("DRAFTS_SETTLE_SECONDS", 2 * 3600))
HEADING_RE = re.compile(r"^(#{1,6} |<summary>)")
REVIEW_NOTES_RE = re.compile(r"<details>\s*<summary>[^<]*Review notes.*</details>", re.S)
CONTEXT_LINES = 1
MAX_SECTION_LINES = 40


def gh_pr(repo, pr):
    out = subprocess.run(["gh", "pr", "view", pr, "-R", repo, "--json", "state,closedAt,body"],
                         capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 else None


def normalize(text):
    """Ignore CRLF and trailing space, which GitHub web edits change, and the AI review notes block, which the user does not edit."""
    text = REVIEW_NOTES_RE.sub("", (text or "").replace("\r\n", "\n"))
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def load(path):
    return json.loads(Path(path).read_text())


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False))


def record(repo, pr, body_file, before_file):
    body, before = normalize(Path(body_file).read_text()), normalize(Path(before_file).read_text())
    DRAFTS_DIR.mkdir(exist_ok=True)
    path = DRAFTS_DIR / f"{repo.replace('/', '_')}-{pr}.json"
    data = load(path) if path.exists() else None
    if data is None or data["processed"]:
        data = {"repo": repo, "pr": pr, "processed": False, "edits": []}
    elif before != data["draft"]:
        data["edits"].append({"drafted": data["draft"], "kept": before})
    data["draft"] = body
    save(path, data)
    print(path)


def section_diff(old, new):
    """List the changed lines of old -> new, each change under the heading above it."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        heading = next((l for l in reversed(old_lines[:i1 + 1]) if HEADING_RE.match(l)), "(top of the body)")
        out.append(f"In section {heading.strip()!r}:")
        out += [f"  context: {l}" for l in old_lines[max(0, i1 - CONTEXT_LINES):i1]]
        out += [f"- {l}" for l in old_lines[i1:i2][:MAX_SECTION_LINES]]
        out += [f"+ {l}" for l in new_lines[j1:j2][:MAX_SECTION_LINES]]
    return out


def analyze(data, live):
    """Return the report lines. Each pair is (drafted by the skill, kept by the user)."""
    pairs = [(e["drafted"], e["kept"]) for e in data["edits"]] + [(data["draft"], normalize(live))]
    lines = []
    for n, (drafted, kept) in enumerate(pairs, 1):
        changes = section_diff(drafted, kept)
        if changes:
            label = "final" if n == len(pairs) else "between two runs of the skill"
            lines += [f"--- PR BODY EDITED ({label}). '-' is the skill text, '+' is what the user kept."] + changes + [""]
    return lines


def compare(path):
    data = load(path)
    pr = gh_pr(data["repo"], data["pr"])
    if pr is None:
        sys.exit(f"Cannot read {data['repo']}#{data['pr']}.")
    print("\n".join(analyze(data, pr["body"])) or "--- PR BODY UNCHANGED")


def closed_age_seconds(pr):
    if pr["state"] == STATE_OPEN or not pr.get("closedAt"):
        return None
    return (datetime.now(timezone.utc) - datetime.fromisoformat(pr["closedAt"].replace("Z", "+00:00"))).total_seconds()


def due():
    entries = []
    for p in sorted(DRAFTS_DIR.glob("*.json")):
        data = load(p)
        if data["processed"]:
            continue
        pr = gh_pr(data["repo"], data["pr"])
        age = closed_age_seconds(pr) if pr else None
        if age is None or age < SETTLE_SECONDS:
            continue
        lines = analyze(data, pr["body"])
        if not lines:
            mark_processed(p, quiet=True)
            continue
        entries.append({"file": str(p), "text": f"PR {data['pr']} was closed.\n" + "\n".join(lines)})
    print(json.dumps(entries))


def mark_processed(path, quiet=False):
    p = Path(path)
    data = load(p)
    data["processed"] = True
    save(p, data)
    if not quiet:
        print(f"Marked {p.name} as processed.")


def list_records():
    for p in sorted(DRAFTS_DIR.glob("*.json")):
        print(f"{'done   ' if load(p)['processed'] else 'pending'} {p}")


if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if cmd == "record" and len(args) == 4:
        record(*args)
    elif cmd == "compare" and len(args) == 1:
        compare(args[0])
    elif cmd == "due" and not args:
        due()
    elif cmd == "mark-processed" and len(args) == 1:
        mark_processed(args[0])
    elif cmd == "list" and not args:
        list_records()
    else:
        sys.exit(__doc__)
