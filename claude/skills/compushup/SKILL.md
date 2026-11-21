---
name: compushup
description: "INVOKE WHEN: User runs /compushup. COVERS: Commit current changes with /atomic-commits, confirm the commits with the user, push, then update the PR description with /describe-pr. DO NOT INVOKE FOR: Anything else."
---

Do these steps in order:

1. Run the `atomic-commits` skill on the current changes.
2. Show the planned commits (files and messages). Then ask the user to confirm with the `AskUserQuestion` tool. STOP and wait for the answer. Do not run `git add`, `git commit`, or any later step before the user approves. If the user asks for changes, update the plan and ask again.
3. After approval, create the commits. Then push the branch. If no PR exists, open it as a draft.
4. Run the `describe-pr` skill to update the PR description.
