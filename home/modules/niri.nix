{ pkgs, ... }:

let
  # The config files are checked with `niri validate` at build time, so a
  # typo in a keybind action fails `nixos-rebuild` instead of silently
  # doing nothing at runtime. The whole set has to be assembled in one
  # directory first, because config.kdl `include`s the other two by
  # relative path and validation follows those includes.
  #
  # pkgs.niri is the same package the session runs (nixos/modules/niri.nix),
  # so the schema being validated against is always the schema in use.
  niri-config = pkgs.runCommand "niri-config" {
    nativeBuildInputs = [ pkgs.niri ];
  } ''
    mkdir -p $out
    cp ${./niri-config/config.kdl} $out/config.kdl
    cp ${./niri-config/keybinds.kdl} $out/keybinds.kdl
    cp ${./niri-config/rules.kdl} $out/rules.kdl

    # screenshot-path contains a `~`, so niri wants HOME set.
    export HOME=$TMPDIR
    niri validate -c $out/config.kdl
  '';
in
{
  # The compositor itself is enabled system-wide from nixpkgs in
  # nixos/modules/niri.nix. This module only places the config.
  #
  # Same multi-file layout as the Arch setup (main branch, .config/niri/):
  # config.kdl is the entry point and `include`s the other two.
  home.file = {
    ".config/niri/config.kdl".source = "${niri-config}/config.kdl";
    ".config/niri/keybinds.kdl".source = "${niri-config}/keybinds.kdl";
    ".config/niri/rules.kdl".source = "${niri-config}/rules.kdl";
  };
}
