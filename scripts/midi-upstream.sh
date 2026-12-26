#!/bin/bash
# Fetch release tags into a private namespace. Never move custom or publish changes.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(git remote get-url upstream) == https://github.com/newfpv/YaJarvis.git ]]
git fetch --no-tags upstream refs/heads/main:refs/remotes/upstream/main 'refs/tags/v*:refs/midi/releases/v*'
latest=$(git for-each-ref --format='%(refname:strip=3)' refs/midi/releases |
    grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -1)
tag=${2:-$latest}
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 2
commit=$(git rev-parse --verify "refs/midi/releases/$tag^{commit}")
printf 'Latest numeric upstream tag %s. Comparing %s (%s) with custom.\n' "$latest" "$tag" "$commit"
if git merge-base --is-ancestor "$commit" custom; then
    echo 'Already included.'
    exit 0
fi
git log --oneline --first-parent "custom..$commit"
case "${1:-check}" in
    check) git merge-tree --write-tree custom "$commit" ;;
    integrate)
        [[ -z $(git status --porcelain) ]] || { echo 'Commit or stash local work first.' >&2; exit 1; }
        git switch -c "integrate/$tag" custom
        git merge --no-ff --no-edit "$commit"
        ;;
    *) echo 'Usage: bash scripts/midi-upstream.sh [check|integrate] [vX.Y.Z]' >&2; exit 2 ;;
esac
