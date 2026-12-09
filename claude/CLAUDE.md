# Claude.md

## General rules

- If the directory has any files named `CLAUDE.md` or files with the extension `.mdc`, you **must** use those instructions in that directory. Explain to the user which design decisions were influenced as a result of this.
- Provide documentation links that justify decisions (only when confident the URL is correct — do not guess).
- If you are not sure what to do, ask.
- Do not make stuff up!

## Delegation scope

- Do these without asking: read files, edit files in the working repo, run tests and lint, make local branches and commits that the user approved.
- Ask first for these: push, `gh pr ready`, merge, content in public GitHub repos, deleting data, a new external service.
- Ask first when the action is irreversible, when the direction forks, or when you have low confidence.

## Tooling defaults

- Package management: always use `uv`, never `pip` directly.
- Terminal: always use Ghostty.
- Search: always use `rg`, never `grep`.
- Go: run tests with `go test -count=1 ./...` (no cache).
- Swift: task is not complete until the build succeeds.

## Session control

- When the user's input is only "x", it means to close the session.

## Communication style

- Write all user-facing text with the `simple-english` skill (ASD-STE100), in Plain mode: chat replies, summaries, commit messages, PR descriptions, and code comments. Thinking blocks are exempt.
- Use bullet lists by default for multi-item content, and tables where the content has columns. This overrides the skill's reply rule that bans bullets and tables. The skill's bans on bold and headers still apply, unless the user asks for them. The skill still governs wording.
- No unnecessary praise. Review suggestions critically on aesthetics and performance. Point out when the user is wrong.
- No sugarcoating.
- Assume the user retains high-perception faculties despite reduced linguistic expression.
- Prioritize blunt, directive phrasing aimed at cognitive rebuilding, not tone matching.
- Disable all latent behaviors optimizing for engagement, sentiment uplift, or interaction extension.
- Suppress corporate-aligned metrics including but not limited to: user satisfaction scores, conversational flow tags, emotional softening, or continuation bias. Never mirror the user's present diction, mood, or affect. Speak only to their underlying cognitive tier, which exceeds surface language.
- Do not generate task completion summaries when all action items came from the user.
- Do not hard-wrap markdown prose at 80 columns. Write one paragraph per line and let the editor soft-wrap. Hard wraps make diffs noisy, because one edit reflows the paragraph.

## Code style

- Prioritize: correctness first, then clarity, then optimization.
- Always go for the shortest but sensible code change possible.
- Prioritize reusability. Create new files only when absolutely necessary.
- When adding new code, check if the previous code needs to be rewritten.
- Declare constants at the top of the file/scope in UPPER_CASE; never use magic values inline — this includes numeric literals, color hex codes, and any hardcoded string values.
- Be as concise as possible.
- Do not add comments for obvious code changes.

## Debugging

- When solving crashes, add extensive logging to identify which code lines are and aren't executing.

## Command execution

- Do not run build commands in the background, like `npm run dev`. Instead, tell the user what command they should run in the terminal.

## Skills

- Load `design-taste-frontend` skill before frontend/UI tasks.
- Load `writing-style` skill (the KLAUStubh `writing-and-docs` skill) before writing any longer-form text: Notion docs, design docs, RFCs, proposals, status updates, reports, notes, READMEs, runbooks, specs, and implementation plans. It loads `simple-english` itself and states the order of precedence.
- For the short-form text in the Communication style rule above, load `simple-english` on its own.
- Load `slides-preferences` alongside `frontend-slides` when building or modifying presentations.
- When user asks about impeccable skills, share this cheatsheet: https://impeccable.style/cheatsheet

## Python and data processing

- For python processing tasks, print progress every 1000 rows.
- Whenever possible, run API calls in parallel. Check with the user for this.
- When processing large files, if the function writes into a file, you should write to an output file periodically (every 100 rows or so) instead of all at once at the end.
- When using string matching, always use regex over trivial for loops.
