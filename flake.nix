{
  description = "Glove80 config: Glorious Engrammer, per-key RGB from editor decorations, layer report";

  inputs = {
    # Firmware source. Build another branch or a local checkout with
    #   --override-input zmk github:themiserymaker/zmk/<branch>
    #   --override-input zmk path:/path/to/zmk
    zmk = {
      url = "github:themiserymaker/zmk/glove80";
      flake = false;
    };
  };

  outputs =
    { self, zmk }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems =
        f:
        builtins.listToAttrs (
          map (system: {
            name = system;
            value = f system;
          }) systems
        );

      # ZMK's own pinned nixpkgs: the toolchain the firmware is known to build with.
      zmkPkgs = system: import "${zmk}/nix/pinned-nixpkgs.nix" { inherit system; };
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = zmkPkgs system;
          firmware = import ./config {
            inherit pkgs;
            firmware = import zmk { inherit pkgs; };
          };
        in
        {
          # Both halves in one glove80.uf2, from the committed config/.
          inherit firmware;
          default = firmware;
        }
      );

      # Host side: the layout the firmware expects. The module sets it for niri.
      lib.xkb = import ./nix/xkb.nix;
      homeManagerModules.default = ./nix/module.nix;
      nixosModules.default = ./nix/module.nix;

      # Tools for regenerating config/ from an editor export.
      devShells = forAllSystems (
        system:
        let
          pkgs = zmkPkgs system;
        in
        {
          default = pkgs.mkShell { packages = [ pkgs.python3 ]; };
        }
      );
    };
}
