#!/usr/bin/env bash
# Post-merge archive ONLY the small verified, source-based readiness decision.
# No NFI coordinates, IDs, plot rows, or raster clips are stored.
set -euo pipefail

output="docs/data/heureka_nfi_independent_validation_gate_334.json"
test -s "$output" || { echo "Missing verified PR334 real source-readiness report" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only Actions ephemeral checkout reset, never user work.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR334_REAL_INDEPENDENCE_DECISION_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive source-audited NFI independent validation gate 334 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR334_REAL_INDEPENDENCE_DECISION_ARCHIVED"
    exit 0
  fi
  echo "PR334_MAIN_PUBLISH_NONFASTFORWARD_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR334 source-readiness report not archived" >&2
exit 1
