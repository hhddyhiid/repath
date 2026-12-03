#!/usr/bin/env sh
# Zero-dependency launcher: ./run.sh [port]
set -eu
cd "$(dirname "$0")"
if [ "$#" -ge 1 ]; then
  export PORT="$1"
fi
exec python3 -m app
