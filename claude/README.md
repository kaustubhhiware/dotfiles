# claude

I've gone all in on claude now.

Made this custom fish function for color coded claude usage [../fish/functions/cst.fish](../fish/functions/cst.fish).

![../images/claude_cst_fish.png](../images/claude_cst_fish.png)

Claude session looks like this, git branch shows status like [fish's bobthefish](https://github.com/oh-my-fish/theme-bobthefish).
The following images shows 3 states: git clean, git staged and git dirty.

Needs [ccstatusline](https://github.com/sirmalloc/ccstatusline).

![../images/claude.png](../images/claude.png)

## Skill self-learning

The script [scripts/skill-learn.py](scripts/skill-learn.py) learns from my corrections and proposes updates to skills. It has three commands:

- `learn`: Reads new session transcripts and the queued flags. Finds my corrections for each skill, and the tool errors that show a wrong step. Writes them as pending lessons.
- `fold`: Merges the lessons of a skill into its `SKILL.md`. It writes a proposed rewrite and does not apply it.
- `review`: Shows each proposal. It changes a skill only after I approve.
- `flag`: Queues a report that a step of a skill is wrong or out of date. The skill runs it, and `learn` reads the queue.

A skill takes part if its folder has both `SKILL.md` and `lessons.md`. The skill reads `lessons.md` at the start of each run. The script calls `claude -p` and needs `uv`. The `rich` library installs on the first run.

### Start the schedule

Two launchd files in [launchd/](launchd/) run the script. Copy them to `~/Library/LaunchAgents/`. The sync script does this copy for the repo and the local machine.

| File | Command | Time |
| --- | --- | --- |
| `com.kaustubh.skill-learn.learn.plist` | `learn` | Every day at 21:00 |
| `com.kaustubh.skill-learn.fold.plist` | `fold` | Every Monday at 16:00 |

The files do nothing until you load them. Run these commands once:

```sh
launchctl load ~/Library/LaunchAgents/com.kaustubh.skill-learn.learn.plist
launchctl load ~/Library/LaunchAgents/com.kaustubh.skill-learn.fold.plist
```

To make sure that the schedule is active, run `launchctl list | rg skill-learn`. Both labels must show. To stop the schedule, run `launchctl unload` with the same paths.

### Trigger it by hand

Run a scheduled job now:

```sh
launchctl start com.kaustubh.skill-learn.learn
launchctl start com.kaustubh.skill-learn.fold
```

Run the script in a terminal:

```sh
~/.claude/scripts/skill-learn.py learn
~/.claude/scripts/skill-learn.py fold
~/.claude/scripts/skill-learn.py review
~/.claude/scripts/skill-learn.py flag <skill> "<what was wrong>" "<suggested fix>"
```

If the first form fails, use `uv run --script ~/.claude/scripts/skill-learn.py review`. `review` is interactive and makes no model call. The scheduled runs write their logs to `~/.claude/skill-learn/learn.log` and `fold.log`.

### References

- [memory-management-for-coding-agents](https://github.com/kaustubhhiware/memory-management-for-coding-agents)
- [Knowledge factory, on the LangChain blog](https://www.langchain.com/blog/knowledge-factory)

## Skills list

- [atomic-commits](skills/atomic-commits/): Splits the changes of a branch into commits that build alone.
- [coding-principles](skills/coding-principles/): Keeps code changes small, simple, and inside the goal.
- [describe-pr](skills/describe-pr/): Fills the pull request template of the repository and applies it with `gh pr edit`.
- [design-taste-frontend](skills/design-taste-frontend/): Builds web interfaces with strict rules for layout, motion, and density.
- [frontend-design](skills/frontend-design/): Writes production frontend code that does not look like generic AI output.
- [frontend-slides](skills/frontend-slides/): Makes HTML presentations in one file, with no build tools.
- [fullstack-guardian](skills/fullstack-guardian/): Builds a feature across the frontend, the backend, and the data flow between them.
- [golang-pro](skills/golang-pro/): Writes Go code for concurrency, gRPC, and microservices. This folder has only a README file, so Claude cannot load it as a skill.
- [python-pro](skills/python-pro/): Writes Python 3.11+ code with type hints, async, and pytest.
- [react-expert](skills/react-expert/): Writes React 18+ components, hooks, and state management.
- [remember](skills/remember/): Adds one rule to the global `~/.claude/CLAUDE.md` file.
- [simple-english](skills/simple-english/): Rewrites technical text with the 53 rules of ASD-STE100.
- [slides-preferences](skills/slides-preferences/): Gives my personal slide rules. Load it with `frontend-slides`.
- [the-fool](skills/the-fool/): Attacks a plan or a decision to find the weak parts.
- [tra](skills/tra/): Translates text between English and Japanese. Runs only on `/tra`.
- [writing-style](skills/writing-style/): Gives my tone and format rules for blog posts.
