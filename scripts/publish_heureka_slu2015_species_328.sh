#!/usr/bin/env bash
# Safely archive BOTH fully recomputed, original-source aggregate JSON files.
# Never publish raw GIS or partial output; retry non-fast-forward main races.
set -euo pipefail

files=(docs/data/heureka_species_age_candidates_327.json
       docs/data/heureka_slu2015_species_volume_candidates_328.json)
for file in "${files[@]}"; do
  test -s "$file" || { echo "Missing real original-source verified evidence $file" >&2; exit 1; }
done
saved="$(mktemp -d)"
trap 'rm -rf "$saved"' EXIT
for file in "${files[@]}"; do
  cp "$file" "$saved/$(basename "$file")"
done

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only temporary Actions checkout reset, never local user changes.
  git reset --hard origin/main
  git checkout -B main origin/main
  for file in "${files[@]}"; do
    mkdir -p "$(dirname "$file")"
    cp "$saved/$(basename "$file")" "$file"
    git add "$file"
  done
  if git diff --cached --quiet; then
    echo "PR327_PR328_REAL_EVIDENCE_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive repaired actual 2018 cover/2010 age and 2015 volume species results [skip ci]"
  if git push origin HEAD:main; then
    echo "PR327_PR328_REAL_EVIDENCE_ARCHIVED"
    exit 0
  fi
  echo "PR327_PR328_MAIN_NONFASTFORWARD_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR327/328 verified small aggregate JSONs could not be archived" >&2
exit 1
