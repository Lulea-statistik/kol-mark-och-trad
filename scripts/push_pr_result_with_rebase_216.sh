#!/usr/bin/env bash
# Push an audited result commit from a GitHub Actions PR head checkout.
# An unrelated workflow may have updated the SAME PR head since checkout.
# Never force-push. Replay local commits on the updated remote head instead.
set -euo pipefail

ref="${1:?pass PR head branch name}"
case "$ref" in
  ""|-*|*/../*|*' '*)
    echo "Invalid branch ref" >&2
    exit 2
    ;;
esac

for attempt in 1 2 3 4; do
  if git push origin "HEAD:refs/heads/$ref"; then
    echo "PASS_VERIFIED_PR_BRANCH_PUSH attempt=$attempt"
    exit 0
  fi
  if [ "$attempt" -eq 4 ]; then
    echo "Failed to push audited result after four attempts" >&2
    exit 1
  fi
  echo "PR head advanced; fetching and rebasing without force push (attempt $attempt)" >&2
  git fetch origin "refs/heads/$ref:refs/remotes/origin/$ref"
  if ! git rebase "refs/remotes/origin/$ref"; then
    git rebase --abort || true
    echo "Concurrent modification could not be rebased safely; refusing to overwrite" >&2
    exit 1
  fi
done
