#!/usr/bin/env bash
# Compile the Tailwind source (build/input.css) into the single served
# stylesheet (css/style.css) using the standalone Tailwind CLI.
# Node is not required.
#
# Usage:
#   build/build.sh              # compile once (minified)
#   TAILWIND_BIN=/path/to/tailwindcss build/build.sh   # use a custom binary
#
# The CLI is cached in build/.cache/ (gitignored) after the first run.
set -euo pipefail

FRONTEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="$FRONTEND_DIR/build/.cache"
VERSION="v4.3.5"
ARCH="linux-x64"

BIN="${TAILWIND_BIN:-}"

if [ -z "$BIN" ]; then
  if [ -x "$CACHE_DIR/tailwindcss" ]; then
    BIN="$CACHE_DIR/tailwindcss"
  else
    echo "Downloading Tailwind CLI ${VERSION} (${ARCH}) ..."
    mkdir -p "$CACHE_DIR"
    curl -fsSL \
      "https://github.com/tailwindlabs/tailwindcss/releases/download/${VERSION}/tailwindcss-${ARCH}" \
      -o "$CACHE_DIR/tailwindcss"
    chmod +x "$CACHE_DIR/tailwindcss"
    BIN="$CACHE_DIR/tailwindcss"
  fi
fi

cd "$FRONTEND_DIR"
"$BIN" --input build/input.css --output css/style.css --minify
echo "Compiled css/style.css"
