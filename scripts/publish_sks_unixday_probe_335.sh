#!/usr/bin/env bash
# Save only a source-verified SMALL public 20km point-probe aggregate
# after the full official ArcGIS ImageServer query has PASSED.
# No private NFI plot position, raw raster, or original GIS clip.
set -euo pipefail

output="docs/data/heureka_sks_unixday_leaf_source_probe_335.json"
test -s "$output" || { echo "Missing real original SKS service result" >&2; exit 1; }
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
    echo "PR335_SKS_UNIXDAY_ORIGINAL_EVIDENCE_ALREADY_PUBLISHED"
    exit 0
  fi
  git commit -m "Archive official SKS omdrev2 UnixDay and leaf-state original service probe 335 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR335_SKS_REAL_SERVICE_PROBE_ARCHIVED"
    exit 0
  fi
  echo "PR335_RETRY_CONCURRENT_MAIN_PUSH $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR335 original source probe not archived" >&2
exit 1
