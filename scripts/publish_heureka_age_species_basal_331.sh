#!/usr/bin/env bash
# Publish only the already verified small age/species-G decision record.
# Never add remote original forest raster clips or invent tree-level records.
set -euo pipefail

output="docs/data/heureka_age_species_basal_gate_331.json"
test -s "$output" || { echo "Missing verified real PR331 report" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only GitHub Actions' disposable checkout is reset.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR331_REAL_SOURCE_GATE_ALREADY_PUBLISHED"
    exit 0
  fi
  git commit -m "Archive Heureka age and species basal area real evidence stop gate 331 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR331_REAL_SOURCE_GATE_PUBLISHED"
    exit 0
  fi
  echo "PR331_CONCURRENT_PUBLISH_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR331 decision report could not be published" >&2
exit 1
