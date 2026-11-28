---
name: ui-implement
description: The user's proven workflow for implementing any UI feature or fix in any repository and any front-end stack. Use this skill whenever the task changes pages, components, styles, copy, or client scripts of a UI, whenever the user names a screen or pastes a URL, complains about how something looks, or asks for a design change, restyle, or UI bug fix, even if they do not say "implement".
---

# ui-implement: the UI workflow

This workflow comes from past UI sessions. It records what worked and what the user corrected. Follow it for any UI change, in any stack.

The user asks for UI work in short messages that state the outcome: a live URL or a screen name, a complaint about the look, and often a reference ("show it like Google Calendar"). Sometimes the text comes from speech or a screen capture and is garbled. Find the intent from the git diff, the file open in the IDE, and the project docs. Do not guess from the literal words.

## 1. Context before code

- Find the project rules first: `CLAUDE.md`, `AGENTS.md`, `.mdc` files, and the README of the UI folder. Find the UI plan or design doc, if one exists, and read it before you write UI code.
- Load a design skill: `design-taste-frontend` for building or restyling, `impeccable:audit` for reviewing. Load `simple-english` before you write or edit any doc or PR text.
- Before you change a shared component, find every consumer with `rg`. A fix on one page must not break another page.
- When the change shows data, read the real values first from the database, the fixtures, or the API. Never invent places, prices, names, or times.
- If the task is more than a trivial fix, state the planned changes and wait for the answer before you edit. Use `AskUserQuestion` for real forks such as layout, scope, or color. Do not invent decisions.

## 2. Work in a worktree

The user keeps the primary checkout for deployment and runs parallel UI streams in other worktrees.

- Sync first: run `git fetch origin` and branch from `origin/<default branch>`, never from a local branch. If a worktree already exists on an older base, delete it, sync, and create it again. The user repeats this instruction in almost every stream.
- Start non-trivial work in its own worktree on its own branch: `git worktree add ../<repo>-<stream> -b <stream> origin/<default branch>`.
- Install dependencies in the new worktree. Dependency folders are not shared.
- Ports: find a free port for each stream. Do not reuse a port that serves another branch. Tell the user which port serves which branch.
- Before you commit, confirm that the current branch and worktree are the intended target. A past session committed to a dead branch and had to reset and redo the work.

## 3. Implementation conventions

Read the project first. A project rule wins over the rules below, except the two rules on `globals.css` and contrast.

- One file holds the design values: `globals.css`. Every color, font, and type size is a token in that file, as a CSS custom property or in the theme block of the framework. No other file defines a design value. Components, inline styles, and other stylesheets use the tokens and never write a raw hex, font, or size. If the project has no `globals.css`, choose the palette with the user (see the rule on palettes below), then create the file at the root of the stylesheets. If the project already has one global stylesheet with tokens, use that file. To tune a value, change the token value, not the token name. A new color gets a new token.
- The `globals.css` in this skill folder is a reference, not a requirement. Do not copy its colors into a project by default. It shows the structure and the contrast level that a project file must have. The reference names tokens by role (surface, border, a text ramp from muted to heading, accent with a hover value, one set for each status), with a near-black heading on a near-white page and one strong accent. Every text token must pass WCAG AAA: 7:1 for normal text and 4.5:1 for large text, on each surface where it appears. The borders of controls must pass 3:1. Compute the ratio for each new pair of tokens before you use it. A light slate such as `#94a3b8` on white is 2.56:1 and fails.
- Palettes: if the project has no `globals.css` and no palette in its docs, ask the user which palette they want before you write any color. If the user already named a vibe, use it as the brief. Do not ask in the abstract. Build prototypes, so the user sees the vibe of this UI and decides by looking. Use the discovery method of the `frontend-slides` skill (Phase 2 in `~/.claude/skills/frontend-slides/SKILL.md`):
  1. Build 3 self-contained HTML prototypes in `.ui-previews/`: one safe option based on the reference `globals.css`, one bold option, and one wildcard that fits this product and its users. Make them clearly different.
  2. Each prototype shows a real screen of this project with real copy: a heading, a card, a form field, a primary button, and a status message. Do not show a swatch sheet. Do not show labels such as "Option A", file names, or token names on the page.
  3. Each prototype passes the contrast rule in the previous bullet.
  4. Open the prototypes for the user. Then ask with `AskUserQuestion`: Style A, Style B, Style C, or mix elements. Name each style in the question, not on the page.
  5. Write `globals.css` from the chosen prototype. Delete `.ui-previews/`.
- A color that marks a data category must not also mark an action. Action buttons use the action color.
- Every visible string goes through the i18n layer of the project, if it has one. A new key must exist in every language file in the same edit, and the translation must be complete. A missing key can throw on render, and this failed three times in past sessions.
- Use tabular numerals for times and prices. Check alignment and spacing. Do not use separator characters (`·`, `•`, `—`, `|`) between UI items, and do not use colored dots for status.
- Accessibility: use honest semantics (a toggle is a button with `aria-pressed`, not a fake `role="tab"`). Use `role="status"` or `role="alert"` for async states. Keep a visible focus ring, a reduced-motion query, AA contrast, and 44px touch targets.
- Keep to the architecture of the project. Do not add a new state store, framework, or pattern when the project has one.
- Removing shared chrome has side effects: dropping a page header can also drop the language toggle. Check what a removal takes with it, and say so.
- Delete dead code. Do not work around it.

## 4. Run the gates, then ask the user to check

1. Find the commands of the project in `package.json`, the README, or `AGENTS.md`. Run the type check, the lint, the build, and the tests, in that order. The target is zero errors and zero warnings.
2. Serve this branch on a free port, in the background if the project allows it. Leave the server running. Do not stop a dev server unless the user asks. The user looks at the result after you finish.
3. Do not check the UI yourself. Ask the user to check it. Give the URL of each touched route, the port, the branch, the worktree path, and what to look at. Do not write "verified" or "works" for visual or click behavior. Past sessions claimed a fix and the user found it broken.

If a review or an audit produced the fixes, run the audit again after the fixes. A fix that breaks what the audit passed is not done.

## 5. Ship

- Do not commit while you work, and do not commit after each tweak. Leave the changes uncommitted until the user asks. One stream made 24 commits and the user had to collapse them.
- When the user asks for commits, copy the commit format of the repository. Make one concern per commit, with a body of full sentences that says why.
- Split commits with `atomic-commits`. Ship the branch with `/compushup`. Never push or merge without an explicit ask from the user. The user merges PRs.
- Record design decisions in the docs of the project in the same change. A code reversal gets a doc fix, and a doc reversal gets a code fix. Past sessions reverted a feature and had to sync the docs twice.

## 6. Cap the fan-out

Parallel subagents are good for separable fixes, one per concern (accessibility, tokens, images). Tell each one to keep changes minimal and not to refactor. Cap the number: the user once stopped a fetch loop at 20. After a background agent reports its state (branch, files, results), check the real git state on disk before you act on the report. Reports have contradicted reality.
