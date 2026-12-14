{ pkgs, ... }:

{
  home = {
    username = "bailey";
    homeDirectory = "/home/bailey";

    # The release you started Home Manager on. Don't change it later.
    stateVersion = "26.05";

    # Your personal apps
    packages = with pkgs; [
      duf
      fd
    ];
  };

  imports = [
    ./modules/shell.nix
    ./modules/git.nix
    ./modules/umbriel.nix
    ./modules/luciole.nix
    ./modules/yazi.nix
    ./modules/kitty.nix
  ];
}
