{ pkgs, ... }:

{
  imports = [
    ./hardware-configuration.nix
    ./nixos/modules/pipewire.nix
    ./nixos/modules/desktop.nix
    ./nixos/modules/umbriel.nix
    ./nixos/modules/niri.nix
  ];

  nixpkgs.config.allowUnfree = true;

  boot = {
    # Use the systemd-boot EFI boot loader.
    loader.systemd-boot.enable = true;
    loader.efi.canTouchEfiVariables = true;

    # Use latest kernel.
    kernelPackages = pkgs.linuxPackages_latest;
  };

  # Configure network connections interactively with nmcli or nmtui.
  networking.hostName = "legion5";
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
    nil # Nix language server
    nixfmt-rfc-style # `nixfmt` binary, used by conform.nvim
    statix # Nix linter, used by nvim-lint
    # nvim-treesitter builds parsers with the tree-sitter CLI + a C compiler.
    # Both must come from nixpkgs: left to itself LazyVim installs a prebuilt
    # tree-sitter via Mason, which NixOS cannot execute.
    tree-sitter
    gcc
    lua-language-server # lua_ls; Mason's prebuilt copy cannot run here
    stylua # Lua formatter, used by conform.nvim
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

  programs.hyprland.enable = true;

  # do not change
  system.stateVersion = "26.05"; # Did you read the comment?

}

