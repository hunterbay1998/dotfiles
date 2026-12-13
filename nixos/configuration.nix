{ config, lib, pkgs, ... }:

{
  imports =
    [ # Include the results of the hardware scan.
      ./hardware-configuration.nix
      ./modules/pipewire.nix
      ./modules/desktop.nix
      ./modules/umbriel.nix
    ];

  nixpkgs.config.allowUnfree = true;

  # Use the systemd-boot EFI boot loader.
  boot.loader.systemd-boot.enable = true;
  boot.loader.efi.canTouchEfiVariables = true;

  # Use latest kernel.
  boot.kernelPackages = pkgs.linuxPackages_latest;

  networking.hostName = "legion5"; # Define your hostname.

  # Configure network connections interactively with nmcli or nmtui.
  networking.networkmanager.enable = true;

  # Set your time zone.
  time.timeZone = "Europe/London";

  # Select internationalisation properties.
  i18n.defaultLocale = "en_US.UTF-8";
  console = {
    font = "ter-v32b";
    packages = [pkgs.terminus_font];
    keyMap = "uk";
  };

  # Define a user account. Don't forget to set a password with ‘passwd’.
  users.users.bailey = {
    isNormalUser = true;
    extraGroups = [ "wheel" ]; # Enable ‘sudo’ for the user
    shell = pkgs.zsh;
    packages = with pkgs; [
      tree
    ];
  };

  #zsh enable
  programs.zsh.enable = true;

  #turn of flakes
  nix.settings.experimental-features = ["nix-command" "flakes"];

  environment.systemPackages = with pkgs; [
    vim # Do not forget to add an editor to edit configuration.nix
    wget
    chromium
    (vscode-with-extensions.override {
      vscodeExtensions = with vscode-extensions; [
        jnoortheen.nix-ide
        tamasfe.even-better-toml
        ms-python.python
        enkia.tokyo-night
      ];
    })
    nil
    git
    stow
    neovim
    fzf
    btop
    kitty
    zsh
    claude-code
    noctalia
    noctalia-greeter

  ];

  # do not change
  system.stateVersion = "26.05"; # Did you read the comment?

}

