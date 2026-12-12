#!/usr/bin/env bash
# Build the sample mod: this decomp plus layer.patch, built by the decomp's own `make` and `make disc` into a copy of your disc.
# The patch is empty, so what comes out is the base game. To make a mod, copy this folder under a new name, give it a name in
# config.json and put your source changes in layer.patch (README.md says how).
#
#   bash examples/sample-mod/build.sh ["your disc.gdi"]      the disc can also be GDI in the decomp's .env
#   bash examples/sample-mod/build.sh --layer                write layer.patch from the changes made in the built copy (build/tree/)
#
# The decomp is never edited or built here: the build works on a copy of it in this folder's build/ (git-ignored).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DECOMP="$(cd "$HERE/../.." && pwd)"          # the decomp this folder is in
WORK="$HERE/build"
TREE="$WORK/tree"                            # the decomp with the layer applied; keeps its build/ so the next build is incremental

EXCLUDES=(--exclude=.git --exclude=/build --exclude=/examples --exclude=__pycache__)   # what a copy of the decomp leaves behind

if [ "${1:-}" = "--layer" ]; then
  # The layer is the difference between the untouched decomp (a/) and the copy you changed (b/), with paths from the repo root.
  [ -d "$TREE" ] || { echo "[ERROR] no built copy yet: build once first"; exit 1; }
  rm -rf "$WORK/a" "$WORK/b"
  mkdir -p "$WORK/a" "$WORK/b"
  rsync -rlpD "${EXCLUDES[@]}" "$DECOMP/" "$WORK/a/"
  rsync -rlpD "${EXCLUDES[@]}" "$TREE/" "$WORK/b/"
  ( cd "$WORK" && diff -ruN a b > "$HERE/layer.patch" ) || [ $? -eq 1 ]
  rm -rf "$WORK/a" "$WORK/b"
  echo "Wrote: $HERE/layer.patch ($(grep -c '^+++ ' "$HERE/layer.patch" || true) files changed)"
  exit 0
fi

[ -f "$DECOMP/.env" ] || { echo "[ERROR] missing $DECOMP/.env (SDK_PATH): copy .env.sample"; exit 1; }
[ -f "$DECOMP/1ST_READ.BIN" ] || { echo "[ERROR] the decomp is not set up: make setup GDI=\"your disc.gdi\""; exit 1; }
set -a
# shellcheck disable=SC1091
source "$DECOMP/.env"
set +a
GDI="${1:-${GDI:-}}"
[ -n "$GDI" ] && [ -f "$GDI" ] || { echo "[ERROR] no disc: bash $0 \"your disc.gdi\", or GDI in $DECOMP/.env"; exit 1; }

# The output is named after your disc and the mod: <your disc's file name> [<name>]
OUT_NAME="$(basename "${GDI%.*}") [$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["name"])' "$HERE/config.json")]"
OUT="$WORK/$OUT_NAME"

echo "##STEP:tree"
# 1. A copy of the untouched decomp. No -t: a file rsync rewrites gets a fresh time, so it is built again. --delete: a change
#    taken out of the layer leaves no stale file. Git metadata, build output and the examples themselves stay behind.
mkdir -p "$TREE"
rsync -rlpD --checksum --delete "${EXCLUDES[@]}" "$DECOMP/" "$TREE/"
# 2. The layer on top. A patch that does not apply stops the build: the decomp moved on, and the layer is made again
#    (README.md). The ceiling stops git finding a repo above the tree: inside one, git apply skips every path and exits 0.
if [ -s "$HERE/layer.patch" ]; then
  echo "applying layer: $(basename "$HERE")"
  ( cd "$TREE" && GIT_CEILING_DIRECTORIES="$(dirname "$TREE")" git apply --whitespace=nowarn "$HERE/layer.patch" ) \
    || { echo "[ERROR] layer.patch does not apply cleanly"; exit 1; }
fi

echo "##STEP:base"
# 3. The decomp's own order: `make` first, the build from the assembly. It leaves build/obj/, which the build from C links with.
( cd "$TREE" && make )

echo "##STEP:game"
# 4. `make disc`: the game built from the C, in a copy of your disc (build/disc-cbuild/). A mod that replaces other disc
#    files writes them here, before or after this step, with tools/8-build/disc_patch.py.
( cd "$TREE" && make disc GDI="$GDI" )

echo "##STEP:disc"
# 5. The disc under the mod's name.
rm -rf "$OUT"
cp -R "$TREE/build/disc-cbuild" "$OUT"
for g in "$OUT"/*.gdi; do [ "$g" = "$OUT/$OUT_NAME.gdi" ] || mv "$g" "$OUT/$OUT_NAME.gdi"; done
echo "Built: $OUT"
echo "##OUTPUT:$OUT/$OUT_NAME.gdi"
