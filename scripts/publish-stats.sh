#!/usr/bin/env bash
set -euo pipefail

# The scheduled job publishes only generated assets, after independent CI.
if git diff --quiet -- assets/stats; then
  exit 0
fi

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git commit -m "chore: refresh profile stats" -- assets/stats
commit=$(git rev-parse HEAD)
candidate="automation/profile-stats-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
git push origin "HEAD:refs/heads/$candidate"

# A token-authenticated push does not start workflows; dispatch explicitly.
gh workflow run check.yml --ref "$candidate"
run_id=''
for attempt in $(seq 1 30); do
  run_id=$(gh run list --workflow check.yml --branch "$candidate" --commit "$commit" --event workflow_dispatch --limit 1 --json databaseId --jq '.[0].databaseId // empty')
  if [[ -n "$run_id" ]]; then
    break
  fi
  sleep 5
done
if [[ -z "$run_id" ]]; then
  echo "Verification run was not found for the generated commit" >&2
  exit 1
fi
gh run watch "$run_id" --exit-status --compact

# A concurrent change to main makes this ordinary push fail safely.
git push origin HEAD:refs/heads/main
git push origin --delete "$candidate"
