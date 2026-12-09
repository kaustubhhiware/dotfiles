#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
# ///
"""Learn from user corrections in Claude Code transcripts and propose skill updates.

learn   Scan new transcripts and agent flags, extract corrections per skill, write PENDING lessons.
fold    Merge lessons.md into SKILL.md per skill, write PROPOSED rewrites.
review  Approve or reject pending lessons and proposed rewrites. Only this command edits skills.
flag    Queue a report that a skill step is wrong or out of date. `learn` reads the queue.

Opt-in: a skill takes part only if its folder has both SKILL.md and lessons.md.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

CLAUDE_DIR = Path.home() / ".claude"
SKILLS_DIR = CLAUDE_DIR / "skills"
PROJECTS_DIR = CLAUDE_DIR / "projects"
BASE_DIR = CLAUDE_DIR / "skill-learn"
WORK_DIR = BASE_DIR / "work"
LESSONS_PENDING_DIR = BASE_DIR / "proposals" / "lessons"
FOLD_PENDING_DIR = BASE_DIR / "proposals" / "fold"
STATE_FILE = BASE_DIR / "state.json"
FLAGS_FILE = BASE_DIR / "flags.jsonl"
DRAFTS_SCRIPT = "scripts/drafts.py"
FLAG_USAGE = 'usage: skill-learn.py flag <skill> "<what was wrong>" ["<suggested fix>"]'
FLAG_TIME_FORMAT = "%Y-%m-%dT%H:%M:%S"
MAX_FLAG_CHARS = 500
ROLE_TOOL_ERROR = "tool_error"
MAX_TOOL_ERROR_CHARS = 300
MAX_TOOL_LABEL_CHARS = 80
USER_REJECT_PREFIX = "The user doesn't want to proceed"
EXCLUDED_PROJECT_MARKER = "skill-learn"
MODEL = "sonnet"
CLAUDE_TIMEOUT_S = 600
WINDOW_EVENTS = 60
MAX_WINDOW_CHARS = 24000
MAX_USER_CHARS = 1500
MAX_ASSISTANT_CHARS = 800
MAX_SKILL_CHARS = 12000
MIN_LESSONS_TO_FOLD = 3
LESSON_PREFIX = "- "
TICKET_ID_RE = re.compile(r"\b[A-Z]{2,}-\d+\b")
COMMAND_RE = re.compile(r"<command-name>/?([^<]+)</command-name>")
# Red, green, and cyan are reserved for diffs. Nothing else uses them.
STYLE_INFO = "blue"
STYLE_HEADING = "bold magenta"
STYLE_PROMPT = "bold yellow"
STYLE_WARN = "bold yellow"
STYLE_DIM = "dim"
STYLE_DIFF_ADD = "green"
STYLE_DIFF_DEL = "red"
STYLE_DIFF_HUNK = "cyan"
STYLE_DIFF_FILE = "bold"
STYLE_PANEL_BORDER = "magenta"
CONSOLE = Console(highlight=False)
SKIP_USER_PREFIXES = ("<system-reminder>", "<local-command", "Base directory for this skill")

LEARN_PROMPT = """You extract lessons for ONE Claude Code skill from a conversation excerpt.
The skill is "{skill}". The excerpt starts where the skill was invoked.

Return ONLY JSON: {{"lessons": ["- Do not ... Why: ...", ...]}}. Return {{"lessons": []}} when unsure.

Rules:
- A lesson needs an explicit user correction, a stated user preference, or a [flag] line (an agent report that a step of THIS skill is wrong or out of date) about how THIS skill works or what it outputs.
- A [tool_error] line is evidence only. It is a lesson only when it shows that a step, command, or name in the skill is wrong or out of date.
- A [draft-edit] block shows drafts that the skill wrote and what the user did with them: EDITED (the text the user submitted instead), DELETED (the user removed it), ADDED BY THE USER (a finding the draft missed), REVIEW BODY EDITED (the overall comment of the review, which the user rewrote), or PR BODY EDITED (a pull request description that the skill wrote: a line that starts with "-" is the skill text, a line that starts with "+" is what the user kept, under the heading where it sits). A ticked checkbox, a ticket key, a link, or an image that the user added to a PR body is a task fact, not a lesson. A clear change in label, wording, tone, length or content is a correction. Do not guess why the user changed something: when no reason is visible, say only what changed in the Why part. When two edits of the same kind point in opposite ways, write no lesson for them. UNCHANGED is not a correction.
- A rejected tool call, a change of plan, or a task-specific fact is NOT a lesson.
- One line per lesson. Format: "- <Do / Do not> <what>. Why: <one line>."
- Skip anything already covered by the skill text, the existing lessons, or the pending lessons below.
- Never include ticket IDs, customer IDs, names, emails, tokens, or file paths of the user's repositories. Generalize.

<skill_md>
{skill_md}
</skill_md>
<existing_lessons>
{lessons}
</existing_lessons>
<pending_lessons>
{pending}
</pending_lessons>
<excerpt>
{excerpt}
</excerpt>"""

FOLD_PROMPT = """You maintain the Claude Code skill "{skill}". Fold its lessons into the skill.

Return ONLY JSON: {{"skill_md": "<full new SKILL.md>", "lessons_md": "<full new lessons.md>"}}.

Rules:
- Merge duplicate lessons. Drop a lesson that a later lesson contradicts.
- A lesson that changes the flow: move it into the matching step of SKILL.md as a normal instruction, then remove it from lessons.md.
- A lesson that is a standing rule: keep it in lessons.md.
- Keep the SKILL.md frontmatter byte for byte. Keep the lessons.md header (title and format line).
- Change nothing else. Do not reword, reorder, or "improve" untouched text.

<skill_md>
{skill_md}
</skill_md>
<lessons_md>
{lessons}
</lessons_md>"""


def log(msg, style=STYLE_INFO):
    CONSOLE.print(Text(msg, style=style))


def print_diff(old, new, name):
    for line in difflib.unified_diff(old, new, f"a/{name}", f"b/{name}"):
        line = line.rstrip("\n")
        if line.startswith(("---", "+++")):
            style = STYLE_DIFF_FILE
        elif line.startswith("@@"):
            style = STYLE_DIFF_HUNK
        elif line.startswith("+"):
            style = STYLE_DIFF_ADD
        elif line.startswith("-"):
            style = STYLE_DIFF_DEL
        else:
            style = ""
        CONSOLE.print(Text(line, style=style))


def opted_in_skills():
    return sorted(p.parent.name for p in SKILLS_DIR.glob("*/lessons.md") if (p.parent / "SKILL.md").exists())


def lesson_lines(text):
    return [line.rstrip() for line in text.splitlines() if line.startswith(LESSON_PREFIX)]


def ask_claude(prompt):
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    cmd = ["claude", "-p", "--model", MODEL, "--tools", "", "--no-session-persistence",
           "--disable-slash-commands", "--output-format", "text"]
    env = {**os.environ, "PATH": f"{Path.home()}/.local/bin:/opt/homebrew/bin:{os.environ.get('PATH', '')}"}
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=WORK_DIR,
                         timeout=CLAUDE_TIMEOUT_S, env=env)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip()[:500])
    start, end = out.stdout.find("{"), out.stdout.rfind("}")
    return json.loads(out.stdout[start:end + 1])


def message_text(content, limit):
    if isinstance(content, str):
        text = content
    else:
        text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
    return text.strip()[:limit]


def tool_label(block):
    command = (block.get("input") or {}).get("command", "")
    return f"{block.get('name')} {command}"[:MAX_TOOL_LABEL_CHARS].strip()


def tool_error_events(content, labels):
    """Return events for failed tool calls. A call that the user rejected is not a failure."""
    if not isinstance(content, list):
        return []
    events = []
    for b in content:
        if b.get("type") != "tool_result" or not b.get("is_error"):
            continue
        text = message_text(b.get("content", ""), MAX_TOOL_ERROR_CHARS)
        if text and not text.startswith(USER_REJECT_PREFIX):
            events.append((ROLE_TOOL_ERROR, f"{labels.get(b.get('tool_use_id'), 'tool')} -> {text}", None))
    return events


def load_events(path):
    """Return a list of (role, text, skill_or_None) for one transcript."""
    events = []
    labels = {}
    for raw in path.read_text(errors="replace").splitlines():
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        msg = d.get("message")
        if d.get("type") not in ("user", "assistant") or not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if d["type"] == "user":
            events.extend(tool_error_events(content, labels))
            text = message_text(content, MAX_USER_CHARS)
            if not text or text.startswith(SKIP_USER_PREFIXES):
                continue
            m = COMMAND_RE.search(text)
            events.append(("user", text, m.group(1) if m else None))
        else:
            if isinstance(content, list):
                for b in content:
                    if b.get("type") != "tool_use":
                        continue
                    labels[b.get("id")] = tool_label(b)
                    if b.get("name") == "Skill":
                        events.append(("assistant", "[invoked skill]", b.get("input", {}).get("skill")))
            text = message_text(content, MAX_ASSISTANT_CHARS)
            if text:
                events.append(("assistant", text, None))
    return events


def skill_windows(events, skills):
    """Map skill -> excerpt text. Overlapping invocations of one skill share a window."""
    out = {}
    last_end = {}
    for i, (_, _, name) in enumerate(events):
        skill = (name or "").split(":")[-1]
        if skill not in skills or i < last_end.get(skill, -1):
            continue
        window = events[i:i + WINDOW_EVENTS]
        if not any(role == "user" for role, _, _ in window[1:]):
            continue
        last_end[skill] = i + WINDOW_EVENTS
        text = "\n\n".join(f"[{role}] {t}" for role, t, _ in window)[:MAX_WINDOW_CHARS]
        out[skill] = out.get(skill, "") + text + "\n\n"
    return out


def load_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {"processed": {}}


def load_flags(skills):
    """Return (raw_line, flag) for each queued flag that names a skill in `skills`."""
    try:
        lines = FLAGS_FILE.read_text().splitlines()
    except OSError:
        return []
    flags = []
    for line in lines:
        try:
            flag = json.loads(line)
        except ValueError:
            continue
        if flag.get("skill") in skills and flag.get("note"):
            flags.append((line, flag))
    return flags


def load_draft_edits(skills):
    """Return {skill: [{"file", "text"}]} for skills that save drafts and have submitted reviews with edits."""
    env = {**os.environ, "PATH": f"{Path.home()}/.local/bin:/opt/homebrew/bin:{os.environ.get('PATH', '')}"}
    edits = {}
    for skill in skills:
        script = SKILLS_DIR / skill / DRAFTS_SCRIPT
        if not script.exists():
            continue
        out = subprocess.run([sys.executable, "-I", str(script), "due"], capture_output=True, text=True, env=env)
        try:
            entries = json.loads(out.stdout)
        except ValueError:
            log(f"{skill}: draft check failed: {out.stderr.strip()[:200]}", STYLE_WARN)
            continue
        if entries:
            edits[skill] = entries
    return edits


def mark_drafts_processed(skill, entries):
    script = SKILLS_DIR / skill / DRAFTS_SCRIPT
    for entry in entries:
        subprocess.run([sys.executable, "-I", str(script), "mark-processed", entry["file"]], capture_output=True)


def flag_text(flag):
    fix = f" Suggested fix: {flag['fix']}" if flag.get("fix") else ""
    return f"[flag] {flag['note']}{fix}\n\n"


def drop_flags(consumed):
    """Remove consumed lines only, so a flag that arrived during the run stays queued."""
    if not consumed:
        return
    kept = [line for line in FLAGS_FILE.read_text().splitlines() if line not in consumed]
    FLAGS_FILE.write_text("".join(f"{line}\n" for line in kept))


def cmd_flag(args):
    skills = opted_in_skills()
    if len(args) not in (2, 3) or args[0] not in skills:
        sys.exit(f"{FLAG_USAGE}\nskills: {', '.join(skills)}")
    flag = {"ts": time.strftime(FLAG_TIME_FORMAT), "skill": args[0], "note": args[1][:MAX_FLAG_CHARS],
            "fix": args[2][:MAX_FLAG_CHARS] if len(args) == 3 else ""}
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    with FLAGS_FILE.open("a") as f:
        f.write(json.dumps(flag) + "\n")
    log(f"flagged {args[0]}")


def cmd_learn():
    skills = opted_in_skills()
    state = load_state()
    LESSONS_PENDING_DIR.mkdir(parents=True, exist_ok=True)
    files = [p for p in PROJECTS_DIR.glob("*/*.jsonl") if EXCLUDED_PROJECT_MARKER not in p.parent.name
             and state["processed"].get(str(p)) != p.stat().st_mtime]
    log(f"{len(files)} new or changed transcripts, skills: {', '.join(skills)}")
    excerpts = {}
    for i, path in enumerate(files, 1):
        for skill, text in skill_windows(load_events(path), skills).items():
            excerpts.setdefault(skill, []).append(text)
        if i % 100 == 0:
            log(f"scanned {i}/{len(files)}")
    flags = load_flags(skills)
    log(f"{len(flags)} queued flag(s)")
    draft_edits = load_draft_edits(skills)
    log(f"{sum(len(v) for v in draft_edits.values())} submitted review(s) with edited drafts")
    for skill, entries in draft_edits.items():
        excerpts[skill] = [f"[draft-edit] {e['text']}\n\n" for e in entries] + excerpts.get(skill, [])
    for skill in {f["skill"] for _, f in flags}:
        # Flags go first, so the length cut at the end of the prompt never drops them.
        excerpts[skill] = [flag_text(f) for _, f in flags if f["skill"] == skill] + excerpts.get(skill, [])
    failed = False
    answered = set()
    for skill, parts in excerpts.items():
        pending_file = LESSONS_PENDING_DIR / f"{skill}.md"
        pending = lesson_lines(pending_file.read_text()) if pending_file.exists() else []
        existing = (SKILLS_DIR / skill / "lessons.md").read_text()
        try:
            result = ask_claude(LEARN_PROMPT.format(
                skill=skill, skill_md=(SKILLS_DIR / skill / "SKILL.md").read_text()[:MAX_SKILL_CHARS],
                lessons=existing, pending="\n".join(pending), excerpt="\n---\n".join(parts)[:MAX_WINDOW_CHARS * 2]))
        except (RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
            log(f"learn failed for {skill}: {e}", STYLE_WARN)
            failed = True
            continue
        answered.add(skill)
        mark_drafts_processed(skill, draft_edits.get(skill, []))
        new = [x.strip() for x in result.get("lessons", []) if x.strip().startswith(LESSON_PREFIX)]
        new = [x for x in new if x not in pending and x not in existing and not TICKET_ID_RE.search(x)]
        if new:
            pending_file.write_text("\n".join(pending + new) + "\n")
            log(f"{skill}: {len(new)} pending lesson(s)")
    drop_flags({line for line, f in flags if f["skill"] in answered})
    if not failed:
        state["processed"].update({str(p): p.stat().st_mtime for p in files})
        BASE_DIR.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state))
    notify_if_pending()


def frontmatter(text):
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    return m.group(0) if m else None


def cmd_fold():
    for skill in opted_in_skills():
        skill_dir = SKILLS_DIR / skill
        lessons = (skill_dir / "lessons.md").read_text()
        if len(lesson_lines(lessons)) < MIN_LESSONS_TO_FOLD:
            continue
        skill_md = (skill_dir / "SKILL.md").read_text()
        try:
            result = ask_claude(FOLD_PROMPT.format(skill=skill, skill_md=skill_md, lessons=lessons))
            new_skill, new_lessons = result["skill_md"], result["lessons_md"]
        except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            log(f"fold failed for {skill}: {e}", STYLE_WARN)
            continue
        if frontmatter(new_skill) != frontmatter(skill_md):
            log(f"{skill}: rejected, frontmatter changed", STYLE_WARN)
            continue
        if new_skill == skill_md and new_lessons == lessons:
            continue
        out = FOLD_PENDING_DIR / skill
        out.mkdir(parents=True, exist_ok=True)
        (out / "SKILL.md").write_text(new_skill)
        (out / "lessons.md").write_text(new_lessons)
        log(f"{skill}: fold proposed")
    notify_if_pending()


def pending_counts():
    lessons = {p.stem: len(lesson_lines(p.read_text())) for p in LESSONS_PENDING_DIR.glob("*.md")}
    folds = [p.name for p in FOLD_PENDING_DIR.glob("*") if p.is_dir()]
    return {k: v for k, v in lessons.items() if v}, folds


def notify_if_pending():
    lessons, folds = pending_counts()
    if (lessons or folds) and shutil.which("osascript"):
        msg = f"{sum(lessons.values())} lesson(s), {len(folds)} fold(s) to review. Run: skill-learn.py review"
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "skill-learn"'])


def prompt_choice(question, choices):
    while True:
        CONSOLE.print(Text(f"{question} [{'/'.join(choices)}] ", style=STYLE_PROMPT), end="")
        answer = input().strip().lower()
        if answer in choices:
            return answer


def cmd_review():
    lessons, folds = pending_counts()
    if not lessons and not folds:
        log("Nothing to review.", STYLE_DIM)
        return
    for skill in lessons:
        pending_file = LESSONS_PENDING_DIR / f"{skill}.md"
        accepted = []
        CONSOLE.print(Text(f"\n{skill}: pending lessons", style=STYLE_HEADING))
        for line in lesson_lines(pending_file.read_text()):
            CONSOLE.print(Panel(Text(line[len(LESSON_PREFIX):]), border_style=STYLE_PANEL_BORDER))
            choice = prompt_choice("accept?", ["y", "n", "q"])
            if choice == "q":
                break
            if choice == "y":
                accepted.append(line)
            pending_file.write_text("\n".join(x for x in lesson_lines(pending_file.read_text()) if x != line) + "\n")
        if accepted:
            target = SKILLS_DIR / skill / "lessons.md"
            target.write_text(target.read_text().rstrip("\n") + "\n" + "\n".join(accepted) + "\n")
        if not lesson_lines(pending_file.read_text()):
            pending_file.unlink()
    for skill in folds:
        out = FOLD_PENDING_DIR / skill
        CONSOLE.print(Text(f"\n{skill}: proposed fold", style=STYLE_HEADING))
        for name in ("SKILL.md", "lessons.md"):
            old = (SKILLS_DIR / skill / name).read_text().splitlines(keepends=True)
            new = (out / name).read_text().splitlines(keepends=True)
            print_diff(old, new, f"{skill}/{name}")
        choice = prompt_choice("apply?", ["y", "n", "q"])
        if choice == "q":
            break
        if choice == "y":
            for name in ("SKILL.md", "lessons.md"):
                shutil.copy(out / name, SKILLS_DIR / skill / name)
        shutil.rmtree(out)


COMMANDS = {"learn": cmd_learn, "fold": cmd_fold, "review": cmd_review}
FLAG_COMMAND = "flag"

if __name__ == "__main__":
    command, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if command == FLAG_COMMAND:
        run = lambda: cmd_flag(args)
    elif command in COMMANDS and not args:
        run = COMMANDS[command]
    else:
        sys.exit(f"usage: skill-learn.py {{{'|'.join([*COMMANDS, FLAG_COMMAND])}}}\n{FLAG_USAGE}")
    try:
        run()
    except (EOFError, KeyboardInterrupt):
        log("\nStopped.", STYLE_DIM)
