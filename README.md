# dotfiles

[Dot, dot dot, dot-dot dot-dot dot-dot.](https://youtu.be/VyZiIuMufTA?si=RyBAJ_Uclv0u7TkJ)

## Sync checklist

```sh
sh scripts/prerun-check.sh # sorts files for diff ease
sh scripts/apps-export.sh
BOSSMAN=<redacted> sh scripts/brew-export.sh
BOSSMAN=<redacted> ./scripts/general-sync.sh          # full sync
BOSSMAN=<redacted> ./scripts/general-sync.sh --step4  # conflicts only (-4 also works)
```

<details>
<summary>Prompt guide</summary>

The sync is interactive. It asks before each step:

- Step 0: for each skill in `~/.claude/skills` that is not in `SKILLS_ALLOW`, the script shows the top of its `SKILL.md` with `bat`. Then it asks `Add to SKILLS_ALLOW? (Y/N)`. `Y` adds the skill to the array in the script and syncs it in this run. `N` adds the skill to `SKILLS_DENY` in the `.env` file of the repo, and the script never asks about it again. Remove the name from that line to get the question back. Step 0 does not run with `--step4`.
- Step 3: for each file that exists only in the repo, the script shows it with `bat`. Then it asks `Copy to source? (Y/N)`. `Y` copies the file to local. `N` skips it.
- Step 4: asks `Proceed to step 4? (Y/N)`. `N` exits the script.

Step 4 clears the terminal before each diff, then asks what to do with the file:

- `c`: open `code --diff --wait <local> <repo>`. Local is the left pane. The repo is the right pane. Save each side you edit, then close the tab.
- `h`: copy the whole local file to the repo.
- `r`: copy the whole repo file to local.
- `s` or Enter: skip.

Set `"diffEditor.originalEditable": true` in the VS Code user settings. Without it the left pane is read-only.

`h` also copies private lines. Check the diff first. The printed diff hides `$BOSSMAN` lines. The `c` view shows every line.
</details>

![images/Screenshot_2026-02-22_at_1.07.54 PM.png](images/Screenshot_2026-02-22_at_1.07.54 PM.png)

## Note: Linux

I used Linux (ubuntu, arch linux) until July 2020, before migrating to Mac. Config files for linux are available on the [linux branch](https://github.com/kaustubhhiware/dotfiles/tree/linux)
![images/Screenshot_2020-07-26_17-11-59.png](images/Screenshot_2020-07-26_17-11-59.png)

## License

The MIT License (MIT) 2017 - [Kaustubh Hiware](https://github.com/kaustubhhiware). Please have a look at the [LICENSE.md](LICENSE.md) for more details.

This repo contains claude skills, plugins that are already open-sourced. Although this repo uses the MIT License, please follow the required licenses specified by specific skill's LICENSES.
