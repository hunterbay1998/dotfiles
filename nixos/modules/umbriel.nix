{ inputs, ... }:

{
  imports = [
    inputs.umbriel.nixosModules.default
  ];

  # Prebuilt binaries for the `cachix` branch live here (see flake.nix).
  nix.settings = {
    extra-substituters = [ "https://noctalia.cachix.org" ];
    extra-trusted-public-keys = [ "noctalia.cachix.org-1:pCOR47nnMEo5thcxNDtzWpOxNFQsBRglJzxWPp3dkU4=" ];
  };

  # Registers itself as a session on whichever display manager is active (SDDM).
  programs.umbriel.enable = true;
}
