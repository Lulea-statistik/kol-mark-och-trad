#!/usr/bin/env bash
# Post-merge archival of ONLY the already numerically verified aggregate JSON.
# Never write or upload the original 10m/25m GIS source data.
set -euo pipefail
file="docs/data/heureka_species_age_candidates_327.json"
test -s "$file" || { echo "Missing PR327 verified real result JSON" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$file" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only the disposable Action checkout is reset, not any user's branch.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$file")"
  cp "$saved" "$file"
  git add "$file"
  if git diff --cached --quiet; then
    echo "PR327_VERIFIED_SPECIES_AGE_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive real original NMD2018 and SLU2010 joint Heureka source audit 327 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR327_VERIFIED_SOURCE_COUNTS_ARCHIVED"
    exit 0
  fi
  echo "PR327_MAIN_RACE_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR327 verified source JSON could not be archived" >&2
exit 1
