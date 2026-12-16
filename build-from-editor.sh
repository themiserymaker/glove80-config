#!/bin/bash
# Editor export -> firmware, in one step.
#
#   ./build-from-editor.sh [export dir] [--exact] [--flash]
#
# Takes the newest .json (+ .keymap) the Glove80 Layout Editor exported
# (default dir: ~/Downloads/engrammer), keeps a copy under editor/, turns the
# key decorations into per-key RGB (scripts/decorations_to_rgb.py), and builds
# glove80.uf2 with the battery proxy + per-layer RGB firmware (build-podman.sh).
# --flash then waits for each half's bootloader drive and copies the firmware.
set -euo pipefail
cd "$(dirname "$0")"

dir="$HOME/Downloads/engrammer"
exact=() flash=0
for arg in "$@"; do
  case "$arg" in
    --exact) exact=(--exact) ;;
    --flash) flash=1 ;;
    *) dir="$arg" ;;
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

((flash)) || { echo "flash: put a half in bootloader mode and copy glove80.uf2 onto its drive, or rerun with --flash"; exit 0; }

# A half in bootloader mode mounts as a UF2 drive whose INFO_UF2.TXT names
# the board. Wait for each half in turn; the same combined file fits both.
flash_one() {
  echo "waiting for a Glove80 bootloader drive ($1)…"
  while :; do
    for info in /run/media/"$USER"/*/INFO_UF2.TXT; do
      [[ -f $info ]] && grep -qi glove80 "$info" || continue
      drive=$(dirname "$info")
      echo "flashing $drive"
      cp glove80.uf2 "$drive"/ && sync || true # the half reboots mid-copy
      # Both halves may mount at the same path: wait for this one to go away.
      while [[ -f $info ]]; do sleep 1; done
      return
    done
    sleep 1
  done
}
flash_one "first half"
flash_one "second half"
echo "done: both halves flashed. Re-pair if the right-half battery does not show."
