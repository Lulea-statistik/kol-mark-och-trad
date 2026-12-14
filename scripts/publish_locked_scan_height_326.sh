#!/usr/bin/env bash
# Safely archive only final small aggregated PR326 original-source evidence.
set -euo pipefail

output="docs/data/heureka_locked_scan_height_326.json"
test -s "$output" || { echo "Missing fully verified PR326 result" >&2; exit 1; }
saved="$(mktemp)"
trap 'rm -f "$saved"' EXIT
cp "$output" "$saved"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Only the disposable Actions checkout is reset.
  git reset --hard origin/main
  git checkout -B main origin/main
  mkdir -p "$(dirname "$output")"
  cp "$saved" "$output"
  git add "$output"
  if git diff --cached --quiet; then
    echo "PR326_REAL_EVIDENCE_ALREADY_PUBLISHED"
    exit 0
  fi
  git commit -m "Archive actual 2018 scan index and height on locked G forest cells 326 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR326_REAL_EVIDENCE_PUBLISHED"
    exit 0
  fi
  echo "PR326_RETRY_NONFASTFORWARD $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: PR326 failed to archive original-source evidence after five retries" >&2
exit 1
