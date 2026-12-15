#!/usr/bin/env bash
# Publish only the source-verified, anonymity-protected NFI plot overlap.
# Never add SLU XLSX, TractID, PlotID, source point positions or rasters.
set -euo pipefail

output="docs/data/heureka_nfi_exact_locked_pixel_overlap_333.json"
test -s "$output" || { echo "Missing real source PR333 anonymous aggregate" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only Actions ephemeral checkout reset, never local user changes.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR333_ANONYMOUS_NFI_GRID_OVERLAP_ALREADY_PUBLISHED"
    exit 0
  fi
  git commit -m "Archive anonymous NFI center vs exact 25m candidate grid source overlap 333 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR333_ANONYMOUS_REAL_NFI_OVERLAP_PUBLISHED"
    exit 0
  fi
  echo "PR333_CONCURRENT_MAIN_PUSH_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR333 privacy-protected result not published" >&2
exit 1
