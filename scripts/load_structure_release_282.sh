#!/usr/bin/env bash
# Prefer previously validated immutable GitHub Release. If not yet archived,
# download original source windows using the existing source-native fetcher.
set -euo pipefail
out="${1:?Usage: load_structure_release_282.sh /tmp/dir}"
tag="lulea-forest-structure-2015-sgd2-v1"
mkdir -p "$out"
if gh release view "$tag" --repo "${GH_REPO:-${GITHUB_REPOSITORY:?GH_REPO or GITHUB_REPOSITORY required}}" >/dev/null 2>&1; then
  echo "Using versioned, SHA256 validated original-data Release $tag"
  gh release download "$tag" --repo "${GH_REPO:-$GITHUB_REPOSITORY}" --dir "$out" --pattern '*.tif' --pattern 'structure_release_manifest_282.json'
  PYTHONPATH=scripts python scripts/verify_structure_release_282.py --directory "$out" --verify
else
  echo "No archived release yet; acquiring sources with original CRS/NoData validation"
  PYTHONPATH=scripts python scripts/fetch_locked_forest_structure_276.py \
    --boundary docs/data/lulea_boundary.geojson \
    --workdir "$out" \
    --report "$out/original_structure_276_sources.json"
  PYTHONPATH=scripts python scripts/verify_structure_release_282.py --directory "$out"
fi
