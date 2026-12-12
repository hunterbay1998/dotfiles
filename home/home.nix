{ pkgs, ... }:

{
  home.username = "bailey";
  home.homeDirectory = "/home/bailey";

  # The release you started Home Manager on. Don't change it later.
  home.stateVersion = "26.05";

  # Your personal apps
  home.packages = with pkgs; [
    hello   # a tiny test program, so we can check this works
  ];
}