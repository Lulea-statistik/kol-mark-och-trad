#!/usr/bin/env bash
# PR325: preserve ONLY the two small, already-verified JSON evidence files.
# Never force-push. Replay onto the latest main without replacing other commits.
set -euo pipefail

files=(docs/data/basal_locked_full_source_324.json
       docs/data/heureka_g_unit_scan_readiness_325.json)
saved="$(mktemp -d)"
trap 'rm -rf "$saved"' EXIT
for file in "${files[@]}"; do
  test -s "$file" || { echo "Missing verified JSON $file" >&2; exit 1; }
  cp "$file" "$saved/$(basename "$file")"
done

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3 4 5; do
  git fetch origin main
  # Temporary clean runner checkout ONLY; never reset local user work.
  git reset --hard origin/main
  git checkout -B main origin/main
  for file in "${files[@]}"; do
    mkdir -p "$(dirname "$file")"
    cp "$saved/$(basename "$file")" "$file"
    git add "$file"
  done
  if git diff --cached --quiet; then
    echo "PR325_SOURCE_JSON_ALREADY_PUBLISHED_NO_CHANGE"
    exit 0
  fi
  git commit -m "Archive verified real locked G 324 and official source gate 325 [skip ci]"
  if git push origin HEAD:main; then
    echo "PR325_VERIFIED_REAL_SOURCE_JSON_ARCHIVED"
    exit 0
  fi
  echo "PR325_CONCURRENT_MAIN_PUSH_RETRY $attempt" >&2
  sleep "$((2*attempt))"
done
echo "ERROR: Failed to publish verified real source JSON after 5 retries" >&2
exit 1
