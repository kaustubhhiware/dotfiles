---
name: atomic-commits
description: |
  INVOKE WHEN: User asks how to split the current branch's changes into atomic commits, or runs /atomic-commits.
  COVERS: Base-branch detection, grouping changed files into commits that build alone, commit wording copied from the branch's own history.
  DO NOT INVOKE FOR: Staging or creating the commits, rewriting history (rebase, squash, amend, fixup), or writing one message for work already staged.
license: MIT
compatibility: claude-code cursor codex gemini-cli opencode
---

# Atomic Commits

Group the changes on this branch into commits where each commit builds and passes
tests alone.

Before you start, read `./lessons.md` in this skill's folder and follow its rules. If a step or a command in this skill is wrong or out of date, run `~/.claude/scripts/skill-learn.py flag atomic-commits "<what was wrong>" "<suggested fix>"`. A scheduled job reads these flags.

## Read-only contract

Run **read** git commands only: `log`, `diff`, `status`, `show`, `rev-parse`,
`merge-base`, `branch`, `symbolic-ref`.

Never run `add`, `commit`, `rebase`, `reset`, `stash`, `restore`, `checkout`,
`switch`, or `push`. The output is one message. The user stages the commits.

## Step 1: Find the base

```bash
git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||'
git branch -r --list 'origin/main' 'origin/master'
```

If the repository has an open PR for this branch and `gh` is available, prefer the
PR's base. A stacked PR bases on a parent branch, not on `main`:

```bash
gh pr view --json baseRefName -q .baseRefName 2>/dev/null
```

Say which base you used in the output.

## Step 2: Read the changes

```bash
base=<base-branch>
git log --oneline "$base..HEAD"
git diff --stat "$base...HEAD"
git status --short
git diff "$base...HEAD"
```

Read the diff, not the stat alone. A file name does not tell you whether two files
are coupled.

## Step 3: Copy the commit convention

```bash
git log --oneline -15 "$base..HEAD"   # this branch first
git log --oneline -15 "$base"          # then the base branch
```

Copy the exact format you find (`[TICKET] type: message`, `type(scope): message`,
or plain prose). Take the ticket ID from the branch's own commits. A branch name
can hold a different ticket than the commits do — the commits win.

If the format has a type, use one of these: `fix`, `feat`, `build`, `chore`, `ci`, `docs`, `style`, `refactor`, `perf`, `test`. Write the type the way the history writes it (for example `docs:` or `docs(scope):`). Pick the type that fits each commit, for example `docs` for a
documentation-only commit and `refactor` for a change that keeps behaviour. If the branch history uses a type not in this list, copy the branch.

- The repository's own commit rule comes first. If the repository has none and the history shows no type, put a type prefix after the ticket key.
- If there is no ticket, use the ticket prefix of the project with `000` (for example `ABC-000`), the same as the PR.
- Write a specific headline. Do not write "lint fix" or "address comments".
- Split by change type: logic, generated output (see the exception in Step 4), mechanical changes, and docs. Do not cap the number of commits.

## Step 4: Group the files

A commit is atomic when it compiles, lints, and passes its tests alone, and when
one sentence states its purpose.

**These couplings force files into the same commit:**

| Coupling | Why |
|---|---|
| A changed or renamed signature | Every call site fails to compile without it |
| A new required struct field or parameter | Every constructor fails to compile |
| A test that asserts new behaviour | The test fails without the code |
| A generated file | It must match its source |
| A migration and its fixture | Tests load both (check `CLAUDE.md` / `AGENTS.md`) |
| A new lint-visible parameter | An unused parameter fails the linter alone |

**These split cleanly:**

- A new file that nothing calls yet, including a pure data or constants file.
- Documentation.
- Independent fixes in unrelated packages.
- A refactor that keeps every signature.

**One exception: large generated output.** When a repository command produces large, purely mechanical output (for example hydrated manifests) and the repository checks that output only on the PR head, put the output in its own commit right after the source commit. Use a plain headline such as `Hydrate YAML manifests`. Do not use this exception for generated code that the source commit needs to build. State the cost in Notes: the source commit alone has stale output.

Order the commits so each one builds on the one before it. Put a data or
constants commit before the commit that reads it.

## Step 5: Verify before you answer

Check all four. Fix the grouping if one fails.

1. Every changed file appears in exactly one commit. The total matches
   `git diff --name-only "$base...HEAD"` plus `git status --short`.
2. For each commit, you can name what breaks if you split it further. If you
   cannot name a break, split it.
3. For each commit, you can state its purpose in one sentence. If you need "and",
   split it.
4. Any file that must split across two commits is flagged. That needs
   `git add -p`, which is interactive, so say the cost and offer the cheaper
   whole-file option.

## Step 6: Output format

Output this and nothing else. No preamble.

Inside each commit, list the files in the order the user should review them: definitions and types first, then logic, then callers, then tests, then docs and config. Show each file as a clickable markdown link with a path relative to the workspace root, for example `[file.go](path/to/file.go)`. Add one short reason for the order if it is not obvious.

```md
## Base: <base> — <N> files, <M> commits

### Commit 1 — `<exact commit message>`

- [file.go](path/to/file.go)
- [file_test.go](path/to/file_test.go)

Cannot split: <one sentence>

### Commit 2 — `<exact commit message>`

...

## Notes

- <a file that needs `git add -p`, an ordering constraint, or "none">
```

## Worked example

Branch with 6 changed files. `git log` on the branch shows
`[ABC-123] feat: add the token bucket limiter`, so the format is
`[TICKET] type: message`. The type is not limited to `feat:` and `fix:`.

The diff shows `Allow` gained a `logger` first parameter, a new `resolveLimit`
function reads two new package-level maps, and a doc page changed.

```md
## Base: main — 6 files, 2 commits

### Commit 1 — `[ABC-123] feat: add the per-route rate limits`

- [limits.go](internal/ratelimit/limits.go)
- [limits_test.go](internal/ratelimit/limits_test.go)

Cannot split: the test reads both maps, so it fails without the data file.

### Commit 2 — `[ABC-123] feat: apply the per-route limit in the limiter`

- [limiter.go](internal/ratelimit/limiter.go)
- [handler.go](internal/server/handler.go)
- [limiter_test.go](internal/ratelimit/limiter_test.go)
- [rate-limiting.md](docs/rate-limiting.md)

Cannot split: `Allow` takes a new first parameter, so the two call sites in
`handler.go` and `limiter_test.go` must change with it. A commit that adds the
parameter before `resolveLimit` uses it also fails the `unparam` linter.

## Notes

- The doc page holds one row for commit 1 and one section for commit 2. To split
  it you need `git add -p`, which is interactive. The whole page in commit 2
  costs you one stale table row in commit 1.
```

## Self-update

When the user corrects this skill's work (a wrong step, a skipped step, a convention they prefer):

1. Put the fix in the correct place. A rule or a mistake to prevent: add it to `./lessons.md`. A change to the flow: edit the step in this file.
2. Write it as an instruction: what to do or not do, and why, in one line.
3. Tell the user which file you changed and the rule you added.

The read-only contract covers the repository. Editing `./lessons.md` in this skill's own folder is allowed.

## Design notes

- Gate 4: step 5 is the verification pass, with four objective checks.
- Gate 5 N/A — single-phase.
