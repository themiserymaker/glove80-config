#!/bin/bash
# Flash both Glove80 halves: watch for each half's bootloader drive and copy
# the firmware onto it as it appears.
#
#   ./flash.sh [firmware.uf2] [halves]     (default: glove80.uf2, 2)
#
# Put a half in bootloader mode (hold a Magic thumb key, tap the outermost
# home-row key of that half) and wait for "flashed half"; then the other
# half. Order does not matter. Needs an automounter
# (udisks/udiskie) that mounts the drive under /run/media/$USER.
#
# Only flash a build of this repo (build-from-editor.sh, build-podman.sh or
# `nix build`): a .uf2 from the web editor lacks the battery proxy, the
# layer report and the per-key RGB.
set -euo pipefail
cd "$(dirname "$0")"

uf2=${1:-glove80.uf2}
halves=${2:-2}
[[ -f $uf2 ]] || { echo "no firmware: $uf2" >&2; exit 1; }

# Snapshot it: a rebuild during the wait must not flash the halves apart.
snap=$(mktemp --suffix=.uf2)
trap 'rm -f "$snap"' EXIT
cp -f "$uf2" "$snap"
echo "firmware: $uf2 ($(sha256sum "$snap" | cut -c1-12))"

# A half in bootloader mode mounts as a UF2 drive whose INFO_UF2.TXT names
# the board. Both halves may mount at the same path, so each one is done
# when its drive goes away, not when the path has been seen.
for ((n = 1; n <= halves; n++)); do
  echo "waiting for half $n of $halves (bootloader drive)…"
  while :; do
    drive=
    for info in /run/media/"$USER"/*/INFO_UF2.TXT; do
      [[ -f $info ]] && grep -qi glove80 "$info" && { drive=$(dirname "$info"); break; }
    done
    [[ -n $drive ]] && break
    sleep 1
  done
  echo "flashing $drive"
  cp "$snap" "$drive"/ && sync || true # the half reboots mid-copy
  while [[ -f $drive/INFO_UF2.TXT ]]; do sleep 1; done
  echo "flashed half $n"
done
echo "done. Re-pair if the right-half battery does not show."
