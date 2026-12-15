#!/usr/bin/env bash
# Post-merge: archive only the newly verified original-source SLU2015 JSON.
# Original PR327 same-cell data has already passed its separate real Actions
# check and exists on main; never overwrite it with an older checkout copy.
# Never add remote original forest raster clips or temporary geometries.
set -euo pipefail

output="docs/data/heureka_slu2015_species_volume_candidates_328.json"
test -s "$output" || { echo "Missing verified real SLU2015 PR328 output" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only the disposable Action checkout is reset, not any user's local tree.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR328_REAL_SOURCE_RESULT_ALREADY_ARCHIVED"
    exit 0
  fi
  git commit -m "Archive real original SLU2015 species vs NMD2018 on 17 blocks [skip ci]"
  if git push origin HEAD:main; then
    echo "PR328_REAL_SOURCE_RESULT_ARCHIVED"
    exit 0
  fi
  echo "PR328_REAL_SOURCE_RETRY_NONFASTFORWARD $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR328 original source result could not be archived" >&2
exit 1
