---
name: compushup
description: "INVOKE WHEN: User asks to commit, push, and update the PR description in one flow, or runs /compushup. COVERS: Commit current changes with /atomic-commits, confirm the commits with the user, push, then update the PR description with /describe-pr. DO NOT INVOKE FOR: A commit alone, a push alone, or a PR description alone."
---

Do these steps in order:

1. Collapse unpushed commits. Find the last pushed point: `origin/<branch>` if the branch is on the remote, otherwise `git merge-base origin/<base> HEAD`. If commits exist after that point, run `git reset <point>` (mixed). This removes the local commits and keeps every code change, unstaged. Never reset, rebase, or amend a commit that is already pushed. Never force-push. To get the latest base, merge `origin/<base>` into the branch and resolve conflicts.
2. Run the `atomic-commits` skill on the current changes.
3. Show the planned commits (files and messages). Then ask the user to confirm with the `AskUserQuestion` tool. STOP and wait for the answer. Do not run `git add`, `git commit`, or any later step before the user approves. If the user asks for changes, update the plan and ask again. Skip this gate when the user says commits need no approval, in the request or earlier in the session. Then show the plan and continue.
4. Create the commits. Then push the branch. If no PR exists, open it as a draft.
5. Run the `describe-pr` skill to update the PR description.
