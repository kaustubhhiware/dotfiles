function gop -d 'open the PR of this branch on browser (repo if no PR)'
    if not git rev-parse --git-dir >/dev/null 2>&1
        echo ">> Not a git repo, dumbass"
        return 1
    end
    gh pr view --web 2>/dev/null; and return
    echo ">> No PR for this branch, opening the repo"
    open $(git remote get-url origin | sed -E 's|^ssh://[^@/]+@|https://|; s|^[^@/:]+@([^:]+):(.*)|https://\1/\2|; s|\.git$||')
end
