{ pkgs, ... }:
{
  programs.kitty = {
    enable = true;

    font = {
      name = "JetBrainsMono Nerd Font";
      package = pkgs.nerd-fonts.jetbrains-mono;
      size = 14;
    };


    settings = {
      background = "#1a1b26";
      background_opacity = "0.7";
      background_blur  = 1;
      dynimic_background_opacity = true;
      confirm_os_window_close = 0;
      enable_audio_bell = false;
    };
  };
}
