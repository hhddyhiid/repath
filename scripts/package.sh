#!/usr/bin/env sh
# Build the submission archive: no caches, no local database, no git metadata.
#
#   sh scripts/package.sh [output.tar.gz]
#
# Default output: downloads/repath-proto-a-v3.tar.gz (relative to the repo).
set -eu
cd "$(dirname "$0")/.."

OUT=${1:-../../downloads/repath-proto-a-v3.tar.gz}
mkdir -p "$(dirname "$OUT")"

# Anything the archive must not carry, as an explicit list so it can be reviewed.
EXCLUDES="--exclude=./var --exclude=.git --exclude=__pycache__ --exclude=*.pyc \
--exclude=*.pyo --exclude=.coverage --exclude=.pytest_cache \
--exclude=./data/model.json --exclude=.DS_Store"

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/repath-proto-a"

# Copy through tar so the exclude list above is the single source of truth.
# shellcheck disable=SC2086
tar -cf - $EXCLUDES . | tar -C "$STAGE/repath-proto-a" -xf -

tar -C "$STAGE" -czf "$OUT" repath-proto-a

echo "wrote $OUT"
echo "--- contents ---"
tar -tzf "$OUT" | sed 's|^repath-proto-a/||' | sort | head -80
