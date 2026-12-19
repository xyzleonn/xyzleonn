#!/usr/bin/env bash
set -euo pipefail

# main only accepts commits with passing pull request checks, so the generated
# cards live on their own branch. The README loads them from there.
branch=profile-stats

git add --force assets/stats
tree=$(git write-tree --prefix=assets/stats/)

parent=()
if git fetch --quiet --depth=1 origin "refs/heads/$branch"; then
  if [[ "$(git rev-parse 'FETCH_HEAD^{tree}')" == "$tree" ]]; then
    echo "Stats are unchanged"
    exit 0
  fi
  parent=(-p "$(git rev-parse FETCH_HEAD)")
fi

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
commit=$(git commit-tree "$tree" ${parent[@]+"${parent[@]}"} -m "chore: refresh profile stats")
git push origin "$commit:refs/heads/$branch"
