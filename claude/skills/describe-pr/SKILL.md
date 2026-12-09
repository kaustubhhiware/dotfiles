---
name: describe-pr
description: |
  INVOKE WHEN: User asks to write or update the pull request description for the current branch, or runs /describe-pr.
  COVERS: Reading the repository PR template, filling its what and why fields in Simplified Technical English, adding a collapsible AI review-notes block, and applying the body with gh pr edit.
  Learns from the user's edits of the body by itself, through the nightly skill-learn job.
  DO NOT INVOKE FOR: Opening a new PR, reviewing the code of a PR, replying to review comments, or writing commit messages.
license: MIT
compatibility: claude-code cursor codex gemini-cli opencode
---

# Describe PR

Fill the repository's PR template with a short what and why, add a collapsible
block of review notes for an AI reviewer, and apply the body to the open PR.

Before you start, read `./lessons.md` in this skill's folder and follow its rules. If a step or a command in this skill is wrong or out of date, run `~/.claude/scripts/skill-learn.py flag describe-pr "<what was wrong>" "<suggested fix>"`. A scheduled job reads these flags.

## Requirements

| Tool | Need | Source | If it is missing |
|---|---|---|---|
| `gh` | required | GitHub CLI | Stop. Tell the user to install it and run `gh auth login`. |
| `git` | required | baseline | — |
| `simple-english` skill | required | personal skill `~/.claude/skills/simple-english/` | Ask user to install this first: https://github.com/AminBlg/SimpleEnglish. |

## Step 1: Preflight

```bash
command -v gh >/dev/null || echo "gh is missing"
gh auth status
gh pr view --json number,url,title,baseRefName,isDraft,state
```

If the branch has no PR, **stop**. Report it and ask whether to open one. Never
open a PR from this skill.

## Step 2: Find the template

```bash
ls .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md \
   .github/PULL_REQUEST_TEMPLATE/*.md PULL_REQUEST_TEMPLATE.md \
   docs/PULL_REQUEST_TEMPLATE.md 2>/dev/null
```

Read the template. Find the two fields that mean **what** and **why**. The
headings differ per repository:

| What | Why |
|---|---|
| `## WHAT` | `## WHY` |
| `## Description` | `## Motivation` |
| `## Changes` | `## Context` / `## Background` |

Keep the template's exact heading text, level, and order. Keep every other
section (the ticket link, the checklists, `## Refs`).

If there is no template, use `## WHAT` and `## WHY`.

## Step 3: Keep what the user already filled

```bash
gh pr view --json body -q .body > <scratchpad>/pr-<number>-before.md
```

Keep this file. Step 8 needs it.

Carry over a filled ticket link, a ticked checkbox, and a `Refs` list. Never
blank a field the user filled. Fill an obvious placeholder (`ABC-000`,
`TICKET-123`) from the branch's commits.

Never overwrite the current body blindly. Merge the new what, why, and review
notes into it, and keep every line the user added, including sections that are
not in the template. If the current body holds content that you cannot place,
show it to the user and ask before you overwrite it.

## Step 4: Read the diff the PR contains

Base on the **PR's own base ref**, not on `main`. A stacked PR bases on a parent
branch.

```bash
base=$(gh pr view --json baseRefName -q .baseRefName)
git log --oneline "origin/$base..HEAD"
git diff --stat "origin/$base...HEAD"
git diff "origin/$base...HEAD"
```

If `CLAUDE.md` or `AGENTS.md` asks for a body against `main` or `master` and the
base is a parent branch, describe this PR's own diff, link the parent PR
(`gh pr list --head "$base" --json number,url`), and say you did so in your reply.

## Step 5: Write what and why

**Invoke the `simple-english` skill first**, pragmatic mode. Then write both
fields under that standard.

The user asked for bullets and tables here. This overrides the `simple-english`
ban on them. Simplified Technical English still governs the wording.

Rules for these two fields:

- Use a bullet list as the default format. One bullet holds one change or one
  reason, in 1 or 2 short sentences.
- Use a table only when the content has columns, for example a before and after
  comparison, or a list of routes with their values. Do not use a table for a
  list that has one column.
- A field of one simple change can stay one short sentence. Do not pad it into
  bullets.
- No sub-headings inside either field.
- **What** states what the diff does. Name the function or the file that carries
  the change.
- **Why** states the reason the change is needed. Do not repeat the what. Write a why for every PR, including a one-line PR ("Reorg", "Same as above", or a link to the alert).
- Link every related PR by number, and say which one merges first. A PR that must wait states its gate ("do not merge before ...").
- A prod PR in a dev and prod pair says "identical to the dev PR" or lists the differences.
- A temporary change states when it ends ("revert when X ends, on <date>").
- State what was verified and what was not (tested in dev, QA done, a CI failure that the PR does not cause). Put evidence in the body: a screenshot, a dashboard link, a chat link for a decision, or a collapsed block with the real command and its output.
- Never invent a ticket key, a link, or a result. When there is no ticket, use the ticket prefix of the project with `000` (for example `ABC-000`). Do not explain the placeholder anywhere in the body.

## Step 6: Write the review notes

Append this block after the last template section, in this exact shape. Skip the block when the repository template or rules forbid it.

```
<details>
<summary> Review notes</summary>

For AI, auto-generated by AI
<WRITE_SUMMARY_HERE>
</details>
```

Use bullet lists for the block, and tables where the content has columns.
Simplified Technical English still governs the wording. Include:

1. A file-by-file table: path, and what changed in it.
2. The contract of each new or changed function, and each changed signature, as
   a bullet list. Use a table when more than three functions share the same
   fields (name, signature, behavior).
3. Test coverage: a table of test name and what it holds. Use bullets when
   there are fewer than three tests.
4. What is out of scope, and any open question the reviewer must answer, as
   bullet lists.
5. Order to review files, as a numbered list.
6. Any points to note for the review, as a bullet list.

## Step 7: Add the screenshots section

Do this step when the user asks for screenshots, or when the template has a
screenshots section. Otherwise skip it.

1. Decide which screens show the change. Take the screenshots and save them in a
   local directory. Do not upload them. Do not open a GitHub issue or commit the
   images to upload them. The user uploads them.
2. Put the section at the very top of the body, above the first template section.
3. Write one `<details><summary>` block per screenshot. The summary is a heading
   that names the screen. Inside the block, write the local file path between
   `<kbd>` and `</kbd>` tags, as a placeholder for the image.
4. Tell the user which file goes in which block, with the directory path.
5. When the user says the images are uploaded, replace each `<kbd>` path with
   the uploaded image.

## Step 8: Apply

Before every apply, including a small update after a new push, fetch the live body again with `gh pr view --json body -q .body`. Diff it against the last body you applied. When they differ, start from the live body and merge your changes into it. Never reuse a body file from earlier in the session, because the user may have edited the body on GitHub in between.

Write the body to a file, then apply it. Never pass a long body inline.

```bash
gh pr edit <number> --body-file <scratchpad>/pr-<number>-body.md
```

If `gh pr edit` succeeds, save the body that you applied. Run it once per apply, not before the edit. The user may edit the body on GitHub, and the saved copy is the only record of what this skill wrote.

```bash
python3 -I ~/.claude/skills/describe-pr/scripts/drafts.py record "$(gh repo view --json nameWithOwner -q .nameWithOwner)" <number> <scratchpad>/pr-<number>-body.md <scratchpad>/pr-<number>-before.md
```

If the command fails, tell the user. The nightly learning job cannot learn from this PR without the record.

## Step 9: Verify

Check all of these, then report the PR URL.

1. `gh pr view --json body -q .body` matches the file you wrote.
2. Every section of the template is present, with its original heading text.
3. What and why use bullets (or one short sentence for a simple change), with
   tables only where the content has columns, and no sub-headings.
4. The `<details>` block is present, and the `</details>` tag closes it.
5. The body matches the pushed diff. Run `git diff --stat "origin/$base...HEAD"`
   after the latest push. Every changed area has a bullet, and no bullet
   describes a change that is not in the diff. Run this check on every update,
   because a body written before a later push is stale.
6. Every related PR is linked by number, and the merge order and every gate are written in the body.

## Worked example

PR #412, base `feature/rate-limiter-core`, template holds `## JIRA Ticket`,
`### Checks`, `## WHAT`, `## WHY`, `## Refs`.

```md
## JIRA Ticket

- [ABC-124](https://example.atlassian.net/browse/ABC-124)

### Checks

* [x] Documentation has been updated (or it is not needed)

## WHAT

- `resolveLimit` reads the per-route limit from `limits.go` and gives it to
  `Allow`. Before, the gateway applied one global limit to every route.
- `resolveLimit` drops back to the global limit after a warn log when a route
  has no entry.
- `limits.go` holds an entry for the three write routes only.

## WHY

- A single global limit lets one heavy write route use the complete budget and
  starve the read routes.
- A per-route limit keeps the budget of each route separate.
- `TestLimits_RouteCoverage` fails when a new write route arrives without an
  entry, so the limit stays a deliberate choice.

## Refs

- Parent PR: #409

<details>
<summary> Review notes for AI </summary>

This PR stacks on `feature/rate-limiter-core` (#409). Its diff holds two commits
and 371 insertions over 6 files.

| File | Change |
|---|---|
| `internal/ratelimit/limits.go` | New. `routeLimits` holds three entries, `routeBurst` holds the matching burst sizes. |
| `internal/ratelimit/limiter.go` | New `resolveLimit`. `Allow` takes a `logger` first parameter. |
| `internal/server/handler.go` | Passes `s.logger`. |

`resolveLimit(logger, route string) (limit int, ok bool)`:

- Returns the entry in `routeLimits` for a known route.
- Returns `ok == false` after a warn log for an unknown route. The caller then
  applies the global limit.
- Never refuses a route because of a missing entry.

| Test | What it holds |
|---|---|
| `TestResolveLimit` | 7 cases. |
| `TestLimits_RouteCoverage` | Fails when a write route has no entry. |

Out of scope:

- The route key matches byte for byte, so a trailing slash misses the map.
- No Datadog counter for a fallback to the global limit.

Order to review:

1. `internal/ratelimit/limits.go`
2. `internal/ratelimit/limiter.go`
3. `internal/server/handler.go`

Open question for the reviewer:

- No one confirmed the three limits against the current traffic. If a limit is
  too low, the route refuses valid requests as soon as this merges.
</details>
```

## Step 10: Learn from the user's edits (automatic)

The user can edit the body on GitHub after this skill applies it. The nightly `skill-learn.py learn` job (launchd, 21:00) reads those edits by itself. No command is needed, and this skill does nothing in this step.

1. The job runs `scripts/drafts.py due`. It lists the saved PRs that are merged or closed at least 2 hours ago and whose body the user changed. A PR that is still open, or that the user left unchanged, produces no lesson.
2. The script cuts the `<details>` review notes block from every body before it compares. The skill regenerates that block, and the user does not edit it.
3. The record also keeps each pair of the draft and the body that the user left before a later run of this skill. So an edit that the user made between two runs is learned too.
4. The job gives each change to the lesson extractor as a `[draft-edit]` block: `PR BODY EDITED`, with the removed lines and the kept lines under the heading where they sit. The extractor does not guess why the user changed something.
5. New lessons wait as PENDING proposals. They reach `./lessons.md` only after the user accepts them with `skill-learn.py review`.
6. To run it now instead of at night: `uv run --script ~/.claude/scripts/skill-learn.py learn`.
7. Do not write lessons from the saved records by hand. Only add a lesson by hand when the user corrects this skill in the conversation (see "Self-update").

## Self-update

When the user corrects this skill's work (a wrong step, a skipped step, a convention they prefer):

1. Put the fix in the correct place. A rule or a mistake to prevent: add it to `./lessons.md`. A change to the flow: edit the step in this file.
2. Write it as an instruction: what to do or not do, and why, in one line.
3. Tell the user which file you changed and the rule you added.

## Design notes

- Gate 4: step 9 is the verification pass, with five objective checks.
- Gate 5 N/A — single-phase, but it chains to `simple-english` at step 5.
