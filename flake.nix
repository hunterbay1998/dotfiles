{
  description = "Bailey's NixOS config";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

    # NEW: Home Manager, same release as your NixOS
    home-manager = {
      url = "github:nix-community/home-manager/release-26.05";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # Umbriel: Noctalia's compositor. Tracks the `cachix` branch (not main) so
    # commits are guaranteed to already have prebuilt binaries on noctalia.cachix.org.
    # Deliberately NOT following our nixpkgs: its cached store paths only match
    # the exact nixpkgs commit its own CI built against.
    umbriel.url = "github:noctalia-dev/umbriel/cachix";
    luciole.url = "github:noctalia-dev/luciole";
  };

  outputs = { self, nixpkgs, home-manager, ... } @ inputs:
    let
      # Shared skeleton for every host: the host's own ./nixos/hosts/<name>
      # directory pulls in nixos/common.nix plus its own hardware-configuration.nix.
      mkHost = hostPath: nixpkgs.lib.nixosSystem {
        specialArgs = { inherit inputs; };
        modules = [
          hostPath

          # Load Home Manager and set it up for bailey
          home-manager.nixosModules.home-manager
          {
            home-manager.useGlobalPkgs = true;
            home-manager.useUserPackages = true;
            home-manager.backupFileExtension = "backup";
            home-manager.extraSpecialArgs = { inherit inputs; };
            home-manager.users.bailey = import ./home/home.nix;
          }
        ];
      };
    in {
      nixosConfigurations.legion5 = mkHost ./nixos/hosts/legion5;
      nixosConfigurations.desktop = mkHost ./nixos/hosts/desktop;
    };
}
