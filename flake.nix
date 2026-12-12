{
  description = "Bailey's NixOS config";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

    # NEW: Home Manager, same release as your NixOS
    home-manager = {
      url = "github:nix-community/home-manager/release-26.05";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = { self, nixpkgs, home-manager, ... }: {   # NEW: home-manager added here
    nixosConfigurations.legion5 = nixpkgs.lib.nixosSystem {
      modules = [
        ./nixos/configuration.nix

        # NEW: load Home Manager and set it up for bailey
        home-manager.nixosModules.home-manager
        {
          home-manager.useGlobalPkgs = true;
          home-manager.useUserPackages = true;
          home-manager.backupFileExtension = "backup";
          home-manager.users.bailey = import ./home/home.nix;
        }
      ];
    };
  };
}
