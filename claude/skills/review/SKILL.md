---
name: review
description: |
  INVOKE WHEN: User asks to review a GitHub PR, or runs /review with a PR link, for example `/review https://github.com/org/repo/pull/123 should_clone=true`.
  COVERS: Read-only code review of one PR. Finds problems that the PR introduced or touched, ranks older problems lower, and suggests fixes as diffs.
model: sonnet
---

# Review

Review a GitHub PR. This is a review only.

Before you start, read `./lessons.md` in this skill's folder and follow its rules. If a step or a command in this skill is wrong or out of date, run `~/.claude/scripts/skill-learn.py flag review "<what was wrong>" "<suggested fix>"`. A scheduled job reads these flags.

## Rules

- Never edit, create, or delete files in the repository under review. The only allowed change is the `gh pr checkout` in Step 2 when `should_clone=true`.
- Never apply fixes. Show every fix as a suggested diff in the answer.
- Never post comments, reviews, or approvals to GitHub. Do not run `gh pr review`, `gh pr comment`, or any `gh api` call that writes.
- Never run tests, linters, builds, or generators. Review the code by reading it only.
- Do not guess. If you are not sure about a finding, say so, or check the code first.
- Write the answer with the `simple-english` skill. Be blunt. Do not praise.

## Input

`/review <github_pr_link> [should_clone=true|false] [effort=low|medium|high|xhigh|max]`

- `github_pr_link`: required. Format `https://github.com/<owner>/<repo>/pull/<number>`. If it is missing or malformed, ask the user for it.
- `should_clone`: optional. Default is `false`.
- `effort`: optional. Default is `high`. It sets how deep Step 5 and Step 5b go:
  - `low`: read the diff only. Check correctness and security. Report only blocking findings.
  - `medium`: read every changed file in full. Do all Step 5 checks. Report blocking and should-fix findings.
  - `high`: do everything in `medium`. Report all severities. Before you keep a finding, read the cited lines again and trace the failing input through callers and callees. Drop the finding if you cannot trace it.
  - `xhigh`: do everything in `high`. Also report findings you could not fully trace. Mark each one `unverified` and say what to check.
  - `max`: do everything in `xhigh`. Also run each Step 5 check as its own pass over all changed files, and list pre-existing problems in the changed files in full. Use `max` only when the user asks for it. It costs the most.
  - Any other value: ask the user to pick one of the five.

## Step 1: Get the PR data

Use the `gh` command for all GitHub access.

1. Read the metadata: `gh pr view <link> --json title,body,baseRefName,headRefName,headRepository,files,commits,additions,deletions`
2. Read the diff: `gh pr diff <link>`

## Step 2: Get the code

**should_clone=true**

The user runs this skill inside a local copy of the repository. Do not clone anything. Use the current working directory.

1. Check that the current directory is a checkout of `<owner>/<repo>` (`git remote -v`). If it is not, look for a checkout of `<owner>/<repo>` among the session's additional working directories and use that directory for the rest of this flow. If none matches, stop and tell the user.
2. Check `git status --porcelain` in that directory. If the working tree has uncommitted changes, stop and ask the user. Do not stash, reset, or discard anything.
3. Remember the current branch (`git branch --show-current`), then run `gh pr checkout <number>` to get the PR branch.
4. Do all file reads in this directory. Use `git diff <base>...HEAD` and `git blame` when you need the origin of a problem.
5. Do not switch back to the previous branch. Tell the user which branch you checked out and which branch they were on.

**should_clone=false**

- Do not clone and do not check out anything.
- Read changed files with `gh api repos/<owner>/<repo>/contents/<path>?ref=<headRefName>` (or `gh pr diff`) when you need more context than the diff gives.
- If the current working directory is a checkout of the same repository, you may read its files for guidelines and surrounding code. Do not change its branch or files. Tell the user if the local copy may not match the PR branch.

## Step 3: Find the coding guidelines

Look for guidelines in the repository (the local checkout, or via `gh api` when `should_clone=false` and there is no matching checkout):

- `CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `*.mdc` files
- `CONTRIBUTING.md`, `docs/` pages about development or coding guidelines
- Lint config (`.golangci.yml`, `ruff.toml`, `.eslintrc*`, and similar)
- `.github/PULL_REQUEST_TEMPLATE.md` and PR title rules (for example `.github/prlint.json`)
- Repository skills about coding guidelines (for example `.claude/skills/*coding-guidelines*`)

Read the ones that apply to the changed files. If none exist, use common best practice for the language and say so in the answer. Cite the guideline (file and rule) when a finding comes from it.

## Step 4: Load language skills

Check the changed file list from Step 1. Use the Skill tool for each match, before you start the review:

- Any `.go` file changed: invoke `golang-pro`.
- Any `python` file changed: invoke `python-pro`.
- Both types changed: invoke both.
- Neither: invoke neither.

Apply the rules of these skills to the changed code. These skills may tell you to run tests, linters, or fixes. Do not do that here. The rules above win: read-only, no tests, no lint. Put their findings in the same output format as the other findings (Step 6), with diffs.

## Step 5: Review

Read every changed file in full, not only the diff hunks. Check callers and callees of changed code. Look for:

- Correctness: logic errors, nil/null handling, error handling, off-by-one, wrong conditions
- Concurrency and races, including check-then-act patterns
- Data and schema: migrations, backwards compatibility, rollback, indexes, data loss
- API and contract changes that break callers
- Security: input validation, secrets, authz, PII
- Failure modes: partial failure, retries, cleanup of half-done state
- Performance: N+1 queries, unbounded loops, missing limits
- Test coverage: new or changed code with no test, missing edge and error cases
- Test quality: weak assertions, tests that pass without the change, tests that check mocks and not behavior
- Docs: out of date or wrong after the change
- Scope: unrelated changes in the PR
- Guideline violations (from Step 3)
- Readability and naming, only when they matter

For each problem, decide its origin:

- **Introduced or affected by this PR**: the PR adds the problem, changes the code around it, or makes it worse or easier to hit. Rank these first.
- **Pre-existing**: the problem is in code the PR does not change and the PR does not affect it. Report it in a separate, lower-priority section. Keep it short.

Check with `git blame` or `git diff <base>...HEAD` (when the PR branch is checked out) or the diff (otherwise) when the origin is not clear.

## Step 5b: Filter

Before you write the answer, review each finding again. Keep only noteworthy findings. Drop a nit if no guideline backs it and it does not affect correctness or readability.

Do not report the ticket number in the PR title, body, or commits (also a placeholder one), or the draft or ready state of the PR. Still check the rest of the PR title (for example its format and whether it says what the PR does). Why: the user ruled that ticket number and draft state are not even nits.

Two checks for every kept finding:

- **Line numbers come from the file, not from the diff.** Resolve each `path:line` against the file at the PR head (`git show <ref>:<path> | rg -n <text>`, `gh api`, or the checkout). Line offsets in the diff output are wrong for the file.
- **Check existing tests before you claim a test gap.** For each "untested" claim, search the existing tests for the function and for its callers (`rg -n <name>` in `*_test.go`). Name the tests you searched. Drop the finding if a test already covers the code, or reduce it to the part that is not covered.

Set the severity of each kept finding:

- **blocking**: a correctness bug or regression, or a Critical or High security issue (for example PII in logs, missing authn/authz, injection, secrets in code), or data loss.
- **should fix**: a real problem that does not break behavior today (Medium security, missing tests, weak failure handling, performance risk).
- **nit**: style, naming, or minor readability.

## Step 6: Answer

Use this structure. Skip empty sections.

```
**PR:** <title> (<link>)
**Scope:** <N files, +A/-D>. One sentence on what the PR does.
**Verdict:** <blocking issues exist / only non-blocking issues / no issues found>

## Introduced by this PR
### 1. <short title> — <blocking | should fix | nit>
- Where: [path/to/file:line](path/to/file#Lline)
- Problem: <what is wrong and what happens in practice>
- Guideline: <rule and source file, only if one applies>
- Suggested fix:
```diff
--- a/path/to/file
+++ b/path/to/file
@@ ... @@
-old line
+new line
```

## Pre-existing (lower priority)
### P1. <short title>
- Where / Problem / Suggested fix (diff), same format. Keep each short.

```

Order rules:

1. Introduced issues come before pre-existing issues, always.
2. Inside each section, order by severity: blocking, should fix, nit. Inside the same severity, put the most important finding first (largest risk to correctness or to the release).
3. Number findings so the user can refer to them.
4. Put the importance order in the list itself. When you list items in a follow-up answer, order them by importance in that list. Do not add a second "order to do it" section at the end.

Test-gap findings:

- Give the test file and the place to add the test first: the function to add or extend, and the line or the neighbouring functions it goes between. Then give the source file and lines the test covers.
- Name the helpers and imports the test needs. Say which ones already exist in the package.

Link rules:

- Write every file reference as a clickable markdown link, in findings and in follow-up answers: `[file.go:42](path/to/file.go#L42)`. Use `#L42-L51` for a range. Do not put a file reference in backticks only.
- If the file is in the workspace and the checkout is the PR branch, use the path relative to the workspace root.
- Otherwise (for example `should_clone=false`, or the file exists only in the PR), link to the PR head on GitHub: `https://github.com/<owner>/<repo>/blob/<head_sha>/<path>#L42`.

Diff rules:

- Make each diff small and valid against the PR head. Use real file paths and context lines.
- Give a diff for every finding. If the fix is not code (a test, a PR title, a PR body claim), write the exact new text or test as a diff. Do not write a prose-only fix. Why: the user had to ask how to address a finding that had no diff.
- If the fix needs a decision from the author, give the diff for the recommended option and name the other option in one line.
- Do not put a value in a diff that you cannot source from the code, the PR, or a guideline. This includes numbers, durations, and limits. If the value needs a choice, use a named constant and say that the author sets the value. Why: a made-up number in a diff looks like advice from the repo, and it can be wrong.
- A diff is a suggestion only. Do not write it to disk.

## Self-update

When the user corrects this skill's work (a wrong step, a skipped step, a convention they prefer):

1. Put the fix in the correct place. A rule or a mistake to prevent: add it to `./lessons.md`. A change to the flow: edit the step in this file.
2. Write it as an instruction: what to do or not do, and why, in one line.
3. Tell the user which file you changed and the rule you added.

The rules above cover the repository under review. Editing `./lessons.md` in this skill's own folder is allowed.

