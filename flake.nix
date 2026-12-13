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

  outputs = { self, nixpkgs, home-manager, ... } @ inputs: {   # NEW: home-manager added here
    nixosConfigurations.legion5 = nixpkgs.lib.nixosSystem {
      specialArgs = { inherit inputs; };
      modules = [
        ./nixos/configuration.nix

        # NEW: load Home Manager and set it up for bailey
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
  };
}
