---
name: improve-skill
description: |
  INVOKE WHEN: User asks to improve or fix a named skill based on how it behaved in this session, or runs /improve-skill, for example `/improve-skill /review`.
  COVERS: Reads the current session, finds mistakes and corrections that involved that skill, proposes the edits to the skill in one AskUserQuestion call, and applies the edits the user accepts.
  DO NOT INVOKE FOR: Creating a new skill, auditing a skill without a session, editing a plugin skill, or editing CLAUDE.md.
---

# Improve a skill from the current session

Use the messages of this session as evidence. Do not use anything else.

## Step 1: Find the skill

1. Take the skill name from the argument. Remove a leading `/`.
2. If there is no argument, find the skills that ran in this session. If more than one ran, ask the user to pick one with AskUserQuestion. If none ran, stop and say so.
3. Look for `~/.claude/skills/<name>/SKILL.md`. If it does not exist, look for `<root>/.claude/skills/<name>/SKILL.md`. Get `<root>` from `git rev-parse --show-toplevel`. Use the first one that exists. Tell the user the path.
4. If neither exists, stop. Tell the user that only personal and project skills are supported. Plugin skills are not.
5. Read `SKILL.md` and, if it exists, `lessons.md` in that folder. Read other files of the skill only when a fix touches them.

## Step 2: Find the fixes

Read the session from the first use of the skill. If the session was compacted, tell the user that some evidence can be missing. Look for these signs:

- The user corrected the skill's work, rejected it, or asked for it again in another form.
- The assistant found its own mistake and withdrew a claim. Examples: a wrong line number, a test gap that was already covered.
- The assistant broke or skipped a rule of the skill.
- Two rules of the skill, or the skill and another loaded instruction, conflicted.
- A step or check was missing and the assistant had to improvise.
- The user asked a follow-up that the skill's output should have answered.

Drop a candidate in these cases:

- The skill already has the rule. Check `SKILL.md` and `lessons.md`.
- The point is about the content of this one task and does not apply to the next run.
- You have no message from this session as evidence.
- The fix is speculative hardening. The session must show that the problem happened.

## Step 3: Write and order the fixes

For each fix, write four things: a short title, the evidence (quote or describe the message), the target (file and step), and the exact edit as old text and new text.

Choose the target:

- A change to the flow: edit the step in `SKILL.md`.
- A short rule to prevent a mistake: add one line to `lessons.md`, in the format of that file. Do this only if `SKILL.md` tells the agent to read `lessons.md`. If not, edit `SKILL.md`.
- Do not create `lessons.md`.

Write each edit in simple English: imperative, one instruction per sentence, and a reason ("Why:") for a rule. Match the style of the file. Do not put names, IDs, secrets, or personal data in the skill.

Order the fixes by importance, most important first:

1. The skill caused a wrong output, a wrong claim, or a risky action.
2. The user corrected or rejected the work, or had to ask twice.
3. The skill broke its own rule, or two rules conflicted.
4. A step or check was missing.
5. A format or taste change.

In the same level, put the fix that the user stated before the fix that you found yourself. Propose at most 4, because AskUserQuestion takes at most 4 questions per call. If there are more, keep the 4 most important and say how many you dropped.

If there is no fix, say so. Do not invent one.

## Step 4: Ask all fixes at once

1. Print every fix in one message, in the order from Step 3. For each fix, give the number, the title, the importance level, the evidence, and the target. Show the edit as a fenced `diff` block. The chat message shows the diff in color. The AskUserQuestion preview does not.
2. Then call AskUserQuestion once, with one question per fix, in the same order.

For each question:

- `header`: `Fix N/M`.
- `question`: the title and the target path. End with `Apply this fix?`. Keep it short, because the diff is in the message above.
- Options: `Accept` and `Reject`, each with a one-line `description`. Put only the new text in the `preview` of `Accept`. Do not use `-` and `+` lines in the preview.
- The user can use "Other" to change the fix or to ask a question.

If the user answers "Other", record the answer with the fix number. Handle it in Step 5.

## Step 5: Follow up the "Other" answers in bulk

Do this once, after the answers of Step 4 come back. Skip it if there is no "Other" answer.

1. For each answer with exact new wording or a new target, update the fix. Treat it as accepted. If the answer gives only a direction, write the wording and ask the fix again in step 3.
2. For each answer that is a question or a discussion, answer all of them in one message.
3. Ask the fixes from step 2 again, in as few AskUserQuestion calls as possible (up to 4 questions per call).

## Step 6: Apply in bulk

1. Make sure that every accepted fix has its final text. Resolve overlaps between fixes.
2. Apply all accepted fixes in one pass with the Edit tool. Edit only files in the skill's folder. Keep the frontmatter valid.
3. If there is no accepted fix, change nothing.
4. Tell the user which files changed, with one line per applied fix. Give the number of rejected fixes.
