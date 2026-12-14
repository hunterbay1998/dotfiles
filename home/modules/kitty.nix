{ pkgs, ... }:
{
  programs.kitty = {
    enable = true;

    font = {
      name = "JetBrainsMono Nerd Font";
      package = pkgs.nerd-fonts.jetbrains-mono;
      size = 12;
    };

    themeFile = "Tokyo Night";

    settings = {
      background = "#1a1b26";
      background_opacity = "0.7";
      confirm_os_window_close = 0;
      enable_audio_bell = false;
    };
  };
}