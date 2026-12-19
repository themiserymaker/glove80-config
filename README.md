# glove80-config

Glove80 running Glorious Engrammer, with per-key RGB taken from the Layout
Editor's key decorations, the right half's battery, and the active layer
reported to the host.

Layout, published in the Layout Editor:
<https://my.moergo.com/glove80/#/layout/user/13edb5c7-9810-454e-9644-ee77db67a9b6>

## Manifest

```
Layout Editor (web) ── export .json ─▶ in/
  └▶ build-from-editor.sh ── decorations_to_rgb.py ─▶ config/  (committed)
       └▶ nix build  |  build-podman.sh ─▶ glove80.uf2 ─▶ both halves
Glove80 (left = central) ── BLE: HID · battery ×2 · layer report
  └▶ host: see Interface
```

| Part                           | Where                                                                 | Needs                            |
| ------------------------------ | --------------------------------------------------------------------- | -------------------------------- |
| Firmware source                | [themiserymaker/zmk](https://github.com/themiserymaker/zmk) `glove80` | —                                |
| Build (Nix)                    | `flake.nix` → `packages.firmware`                                     | nix with flakes                  |
| Build (no Nix)                 | `build-podman.sh`                                                     | podman, git, network             |
| Layout                         | `editor/` (export), `config/` (generated)                             | python (to regenerate `config/`) |
| Settings the editor cannot set | `config/base.conf`                                                    | —                                |
| Flash                          | `flash.sh` (watches each half's bootloader drive)                     | udisks / any automounter         |
| Host layout                    | `nix/xkb.nix`; `homeManagerModules.default` sets it for niri          | niri-flake (optional)            |

## Build and flash

### From a Layout Editor change

1. **Import first.** Import `editor/layout.json` into the
   [Layout Editor](https://my.moergo.com/glove80/) before you change
   anything. An export from an older copy overwrites the changes made here
   since then.
2. **Edit and export.** Make the change in the editor, then export the
   `.json` into `in/` (git-ignored; set it as the browser's download
   folder, or move the file there). The editor's own `.uf2` is not needed.
3. **Relink.** Engrammer keeps a second copy of the base layer: the
   `KEY_`/`LAY_` table in Custom Defined Behaviors and the home row helper
   layers. After moving base-layer keys, bring them back in line, and put
   the fingerprint on the keys that hold each layer:

   ```sh
   python3 scripts/relink.py [export.json]
   ```

   This rewrites the newest export in `in/` (or the file given) in place.
   `scripts/check_layers.py <json>` prints `ok` when nothing points at a
   missing layer.

4. **Build.** This takes the newest `.json` in `in/` (or the directory
   given). It copies the export to `editor/` and renders the keymap, then
   turns the key decorations into per-key RGB in `config/` and
   builds `glove80.uf2`:

   ```sh
   ./build-from-editor.sh [dir] [--exact] [--flash]
   ```

   - `--exact` sends the decoration colours unchanged. By default they are
     made vivid, because pastels look white on an LED.
   - `--flash` runs `flash.sh` after the build.
   - Keys without a colour are dim grey (`0x202020`). To change that, run
     `scripts/decorations_to_rgb.py --default RRGGBB` (`000000` = off).

5. **Flash** both halves, as below.
6. **Commit** `editor/` and `config/`. Then import `editor/layout.json`
   into the editor again, because relink changed it.

### Rebuild without the editor

```sh
nix build .#firmware      # the committed config/ → result/glove80.uf2
./build-podman.sh [ref]   # the same, with podman (zmk ref, default glove80)
```

Set `ZMK_REPO=<path to a zmk checkout>` to build its committed but unpushed
state with `build-podman.sh`.

### Flash

```sh
./flash.sh [file.uf2] [halves]   # default: glove80.uf2, 2
```

`flash.sh` waits for each half's bootloader drive and copies the firmware
onto it. Run it, then for each half in turn (order does not matter):

1. Hold a **Magic** thumb key (upper middle thumb) and tap that half's
   **outermost home-row key**. The half mounts as a drive. That needs an
   automounter that mounts under `/run/media/$USER`, such as udisks or
   udiskie.
2. Wait for `flashed half N`. The half reboots on its own.

Only flash a `.uf2` built here. The Layout Editor's `.uf2` has no battery
proxy, no layer report and no per-key RGB. If the right half's battery
does not show afterwards, re-pair the keyboard.

## Nix (host)

```nix
# flake inputs
glove80.url = "github:themiserymaker/glove80-config";

# Home Manager (or NixOS) imports
imports = [ inputs.glove80.homeManagerModules.default ];
```

The module sets niri's layout to `us` / `altgr-intl` when niri-flake's
`programs.niri.settings` exists (as defaults; `glove80.niri.enable = false`
turns it off). Other desktops read `inputs.glove80.lib.xkb`.

## Interface

What a desktop implements to use the keyboard; nothing here depends on one.

- **Keyboard layout:** `us`, variant `altgr-intl` (`nix/xkb.nix`). The
  firmware lays out the alphas and sends US keycodes; its Umlaut layer sends
  AltGr+q/p/y/s for ä/ö/ü/ß. Set it per device where the desktop can
  (Hyprland `device { name = glove80-keyboard … }`, also the wired
  `moergo-glove80-left-keyboard`); niri can only set it for every keyboard.
- **Battery:** two Battery Level characteristics (`0x2A19`) under the
  device: first left, second right.
- **Active layer** (left half, over BLE only): service
  `14c6db26-7c18-4f58-9f87-12d859a761bd`, characteristic
  `e7112718-45d4-41ab-9e89-d4ae696da89e`, read + notify, encrypted. Value,
  little-endian: `u8 version (1)`, `u8 highest layer`, `u32 active-layer
bitmask`. The base layer is implied: only base active reads `0, 0`.
  Notifications last only as long as the subscribing D-Bus client.
- **Layer names and colours:** `editor/layout.json` (`layer_names`, key
  `decoration.background`).

---

# MoErgo Glove80 Custom Configuration for ZMK

![MoErgo Logo](moergo_logo.png)

This repo is the official ZMK configuration of the MoErgo Glove80 wireless split contoured keyboard. Use it to develop your own keymap and easily build your own ZMK firmware to run on your Glove80.

**NOTE: You can also customize the layout of your Glove80 keyboard with the Glove80 Layout Editor webapp. For most users Glove80 Layout Editor is the recommended and simpler option. More information is available at the official MoErgo Glove80 Support site (see resources below).**

These steps will get you using your keymap on your keyboard in the fastest time possible. It uses the GitHub Actions feature to build your firmware online.

If you are looking to dig deeper into ZMK and develop new functionality, it is recommended to follow the steps of installing ZMK as found on the official ZMK documentation site (linked below).

## Resources

- The [official MoErgo Glove80 Support](https://moergo.com/glove80-support) web site. Glove80 documentation and other technical resources.
- The [official MoErgo Discord Server](https://moergo.com/discord). Instant conversations with other Glove80 users.

- The [official ZMK Documentation](https://zmk.dev/docs) web site. Find the answers to many of your questions about ZMK Firmware.
- The [official ZMK Discord Server](https://discord.gg/8cfMkQksSB). Instant conversations with other ZMK developers and users. Great technical resource!

- The [official Glove80 ZMK Distribution](https://github.com/moergo-sc/zmk). Repositiory for ZMK firmware customized for Glove80.

## Instructions

1. Log into, or sign up for, your personal GitHub account.
2. Create your own repository using this repository as a template ([instructions](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)) and check it out on your local computer.
3. Edit the keymap file(s) to suit your needs
4. Commit and push your changes to your personal repo. Upon pushing it, GitHub Actions will start building a new version of your firmware with the updated keymap.

## Firmware Files

To locate your firmware files and reflash your Glove80...

1. log into GitHub and navigate to your personal config repository you just uploaded your keymap changes to.
2. Click "Actions" in the main navigation, and in the left navigation click the "Build" link.
3. Select the desired workflow run in the centre area of the page (based on date and time of the build you wish to use). You can also start a new build from this page by clicking the "Run workflow" button.
4. After clicking the desired workflow run, you should be presented with a section at the bottom of the page called "Artifacts". This section contains the results of your build, in a file called "glove80.uf2"
5. Download the glove80.uf2
6. Flash the firmware to Glove80 according to the user documentation on the official Glove80 Glove80 Support website (linked above)

Your keyboard is now ready to use.
