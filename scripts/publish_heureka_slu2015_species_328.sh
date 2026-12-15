#!/usr/bin/env bash
# Archive only the successfully recomputed numeric aggregate PR328 JSON.
# Never add remote original forest raster clips or temporary geometries.
set -euo pipefail

output="docs/data/heureka_slu2015_species_volume_candidates_328.json"
test -s "$output" || { echo "PR328 real original source aggregate JSON missing" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only the disposable Action checkout is reset.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR328_SOURCE_QA_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive real original SLU2015 species volume on locked Heureka cells 328 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR328_REAL_SOURCE_QA_ARCHIVED"
    exit 0
  fi
  echo "PR328_MAIN_NONFASTFORWARD_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR328 source QA not archived after safe retries" >&2
exit 1
