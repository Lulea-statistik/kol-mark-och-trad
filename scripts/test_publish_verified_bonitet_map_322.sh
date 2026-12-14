#!/usr/bin/env bash
# Integration test for original PR321 data-only publisher.
# A second clone pushes to main after the first clone checked out main.
# The publication code must then fetch the latest main without discarding it.
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/publish_verified_bonitet_map_322.sh"
test -s "$src"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git init --bare --initial-branch=main "$tmp/remote.git" >/dev/null
git clone -q "$tmp/remote.git" "$tmp/seed"
git -C "$tmp/seed" config user.name "Test source seed"
git -C "$tmp/seed" config user.email "source@example.test"
printf 'initial source\n' > "$tmp/seed/README.md"
git -C "$tmp/seed" add README.md
git -C "$tmp/seed" commit -q -m "Seed remote main"
git -C "$tmp/seed" push -q origin main

git clone -q "$tmp/remote.git" "$tmp/writer"
git clone -q "$tmp/remote.git" "$tmp/other"

mkdir -p "$tmp/writer/docs/data"
printf '%s\n' '{"status":"synthetic_publication_transaction_only","locked_cells":1286044}' > "$tmp/writer/docs/data/bonitet_growth_reference_321.json"

git -C "$tmp/other" config user.name "Concurrent publisher"
git -C "$tmp/other" config user.email "concurrent@example.test"
printf 'simulated concurrent push\n' > "$tmp/other/README.md"
git -C "$tmp/other" add README.md
git -C "$tmp/other" commit -q -m "Concurrent update to main"
git -C "$tmp/other" push -q origin main

(cd "$tmp/writer" && bash "$src")
git clone -q "$tmp/remote.git" "$tmp/verify"
test "$(cat "$tmp/verify/README.md")" = "simulated concurrent push"
test -s "$tmp/verify/docs/data/bonitet_growth_reference_321.json"
grep -q '"locked_cells":1286044' "$tmp/verify/docs/data/bonitet_growth_reference_321.json"
printf '%s\n' 'PASS_CONCURRENT_PUSH_CONTENT_PRESERVED'

# A second run must be idempotent, not generate a redundant commit.
before="$(git -C "$tmp/verify" rev-parse HEAD)"
(cd "$tmp/writer" && bash "$src")
after="$(git -C "$tmp/remote.git" rev-parse refs/heads/main)"
test "$before" = "$after"
printf '%s\n' 'PASS_IDEMPOTENT_PUBLISH_NO_EXTRA_COMMIT'
