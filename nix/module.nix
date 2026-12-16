# Host side of the Glove80: the keyboard layout its firmware expects.
#
# Import into Home Manager or NixOS. With niri-flake's `programs.niri.settings`
# present, it sets niri's keyboard layout. niri has no per-device layout, so
# this applies to every keyboard; the values are defaults, override them to
# keep another layout for other keyboards.
{
  config,
  lib,
  options,
  ...
}:
let
  cfg = config.glove80;
  hasNiri = lib.hasAttrByPath [ "programs" "niri" "settings" ] options;
in
{
  options.glove80 = {
    xkb = lib.mkOption {
      type = lib.types.attrsOf lib.types.str;
      default = import ./xkb.nix;
      readOnly = true;
      description = "The XKB layout and variant the firmware expects from the host.";
    };
    niri.enable = lib.mkOption {
      type = lib.types.bool;
      default = true;
      description = "Set niri's keyboard layout to `glove80.xkb` (needs niri-flake).";
    };
  };

  config = lib.optionalAttrs hasNiri {
    programs.niri.settings.input.keyboard.xkb = lib.mkIf cfg.niri.enable {
      layout = lib.mkDefault cfg.xkb.layout;
      variant = lib.mkDefault cfg.xkb.variant;
    };
  };
}
