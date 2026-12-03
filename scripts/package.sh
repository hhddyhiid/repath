#!/usr/bin/env sh
# Build the submission archive: no caches, no local database, no git metadata.
#
#   sh scripts/package.sh [output.tar.gz]
#
# Default output: downloads/repath-proto-a-v4.tar.gz (relative to the repo).
set -eu
cd "$(dirname "$0")/.."

OUT=${1:-../../downloads/repath-proto-a-v4.tar.gz}
mkdir -p "$(dirname "$OUT")"

# Anything the archive must not carry, as an explicit list so it can be reviewed.
EXCLUDES="--exclude=./var --exclude=.git --exclude=__pycache__ --exclude=*.pyc \
--exclude=*.pyo --exclude=.coverage --exclude=.pytest_cache \
--exclude=./data/model.json --exclude=.DS_Store"

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/repath"

# The archive root is 'repath' (the GitHub repo name), so every `cd repath` in the
# README is true of the checkout and of the archive alike.
# Copy through tar so the exclude list above is the single source of truth.
# shellcheck disable=SC2086
tar -cf - $EXCLUDES . | tar -C "$STAGE/repath" -xf -

tar -C "$STAGE" -czf "$OUT" repath

echo "wrote $OUT"
echo "--- contents ---"
tar -tzf "$OUT" | sed 's|^repath/||' | sort | head -80
