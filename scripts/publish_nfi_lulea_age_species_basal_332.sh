#!/usr/bin/env bash
# Store only privacy-protected original field-source aggregate on latest main.
# Never push source NFI workbook, field plot geometry or ID.
set -euo pipefail

output="docs/data/heureka_nfi_lulea_age_species_basal_332.json"
test -s "$output" || { echo "Missing real original NFI field-source report" >&2; exit 1; }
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
    echo "PR332_REAL_OBSERVATION_COVERAGE_ALREADY_PUBLISHED"
    exit 0
  fi
  git commit -m "Archive anonymous SLU NFI age and species basal area coverage on Lulea 332 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR332_REAL_NFI_FIELD_COVERAGE_PUBLISHED"
    exit 0
  fi
  echo "PR332_NONFASTFORWARD_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR332 NFI data coverage not archived" >&2
exit 1
