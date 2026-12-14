#!/usr/bin/env bash
# Publish only the already verified small bonitet/GIS JSON to main.
# Regenerate it first in the calling workflow. This script protects against
# another workflow pushing to main after Actions checked out the branch.
set -euo pipefail

output="docs/data/bonitet_growth_reference_321.json"
if [ ! -s "$output" ]; then
  echo "Missing verified PR321 publication JSON: $output" >&2
  exit 1
fi

saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

for attempt in 1 2 3 4 5; do
  echo "PR322_PUBLISH_ATTEMPT $attempt"
  git fetch origin main
  # The runner is disposable. Reset ONLY this temporary checkout to the
  # current remote main, and restore the checked, already verified JSON.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR322_PUBLISHED_NO_CHANGE original verified data already on latest main"
    exit 0
  fi
  git commit -m "Publish verified SIS/bonitet 20km source data 321 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR322_PUBLISHED_VERIFIED_JSON to latest main"
    exit 0
  fi
  echo "PR322_NONFASTFORWARD_RETRY $attempt" >&2
  sleep "$((attempt * 2))"
done

echo "ERROR: Failed to publish after five verified-data-only retries" >&2
exit 1
