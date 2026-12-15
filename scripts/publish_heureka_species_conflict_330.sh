#!/usr/bin/env bash
# Publish only the already verified real-source aggregate PR330 JSON.
# Fail closed on missing source, never push raster clips or force changes.
set -euo pipefail

output="docs/data/heureka_species_conflict_decision_330.json"
test -s "$output" || { echo "Missing real source PR330 decision evidence" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only clean disposable GitHub runner checkout, never users' work.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR330_DECISION_EVIDENCE_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive verified same-cell NMD2018 SLU2015 spruce discrepancy audit 330 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR330_DECISION_EVIDENCE_ARCHIVED"
    exit 0
  fi
  echo "PR330_CONCURRENT_PUSH_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR PR330 source evidence archival failed" >&2
exit 1
