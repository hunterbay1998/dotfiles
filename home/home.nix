{ pkgs, ... }:

{
  home.username = "bailey";
  home.homeDirectory = "/home/bailey";

  # The release you started Home Manager on. Don't change it later.
  home.stateVersion = "26.05";

  imports = [
    ./modules/shell.nix
    ./modules/git.nix
    ./modules/umbriel.nix
    ./modules/luciole.nix
    ./modules/yazi.nix
    ./modules/kitty.nix
  ];

  # Your personal apps
  home.packages = with pkgs; [
    duf
    fd
  ];
}
