#!/bin/bash
# Local Glove80 build with rootless podman (this host has no docker buildx).
# Usage: ./build-podman.sh [zmk ref, default glove80]  -> ./glove80.uf2
set -euo pipefail
IMAGE=localhost/glove80-zmk-config
# Firmware source: the user's fork (moergo-sc/zmk + darknao's per-key RGB,
# PR #36, on v26.09). Override with ZMK_REPO / a ref argument.
ZMK_REPO="${ZMK_REPO:-https://github.com/themiserymaker/zmk.git}"
BRANCH="${1:-glove80}"

podman image exists "$IMAGE" ||
  podman build --from docker.io/nixpkgs/nix:nixos-23.11 -t "$IMAGE" .

# The image's own entrypoint keeps its \$ escapes under podman, so run the
# same steps here instead.
# A local checkout (e.g. ZMK_REPO=~/Projects/github/quantumfate/zmk) builds
# its committed-but-unpushed state: mount it and fetch from the mount.
mount=()
if [[ -d $ZMK_REPO ]]; then
  mount=(-v "$(realpath "$ZMK_REPO"):/zmk-local:ro,Z")
  ZMK_REPO=/zmk-local
fi

podman run --rm -v "$PWD:/config:Z" "${mount[@]}" -e BRANCH="$BRANCH" -e ZMK_REPO="$ZMK_REPO" --entrypoint bash "$IMAGE" -c '
  set -euo pipefail
  git config --global --add safe.directory "*"
  cd /src && git fetch -q "$ZMK_REPO" "+$BRANCH:refs/build/target" && git checkout -q --detach refs/build/target
  cd /config
  nix-build ./config --arg firmware "import /src/default.nix {}" -j2 -o /tmp/combined
  install /tmp/combined/glove80.uf2 ./glove80.uf2'
echo "built: $PWD/glove80.uf2 ($ZMK_REPO $BRANCH)"
