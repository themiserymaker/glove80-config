#!/bin/bash
# Editor export -> firmware, in one step.
#
#   ./build-from-editor.sh [export dir] [--exact] [--flash]
#
# Takes the newest .json (+ .keymap) the Glove80 Layout Editor exported
# (default dir: in/), keeps a copy under editor/, turns the
# key decorations into per-key RGB (scripts/decorations_to_rgb.py), and builds
# glove80.uf2 with the battery proxy + per-layer RGB firmware (build-podman.sh).
# --flash then runs flash.sh: it waits for each half's bootloader drive.
set -euo pipefail
cd "$(dirname "$0")"

dir=in
exact=() flash=0
for arg in "$@"; do
  case "$arg" in
    --exact) exact=(--exact) ;;
    --flash) flash=1 ;;
    *) dir=$(cd "$OLDPWD" && realpath -m -- "$arg") ;; # relative to the caller
  esac
done

# Newest export of each kind; the editor names both after the layout title.
# A .json without a matching .keymap (or newer than it) is rendered here,
# against the last export in editor/ (scripts/editor_compile.py).
json=$(command ls -t "$dir"/*.json 2>/dev/null | head -1 || true)
keymap=$(command ls -t "$dir"/*.keymap 2>/dev/null | head -1 || true)
[[ -n $json ]] || { echo "no .json export in $dir" >&2; exit 1; }

mkdir -p editor
if [[ -n $keymap && ! $keymap -ot $json ]]; then
  echo "export: $(basename "$json") + $(basename "$keymap")"
  cp -f "$keymap" editor/layout.keymap.new
else
  echo "export: $(basename "$json") (keymap rendered from it)"
  python3 scripts/editor_compile.py "$json" editor/layout.json editor/layout.keymap >editor/layout.keymap.new
fi
cp -f "$json" editor/layout.json
mv -f editor/layout.keymap.new editor/layout.keymap

python3 scripts/decorations_to_rgb.py editor/layout.json editor/layout.keymap "${exact[@]}"
./build-podman.sh

((flash)) || { echo "flash: ./flash.sh (watches for each half's bootloader drive)"; exit 0; }

exec ./flash.sh glove80.uf2
