_:

{
  # Scrollable-tiling Wayland compositor. Ships in nixpkgs, so unlike
  # umbriel this needs no flake input of its own.
  #
  # Enabling it also pulls in the package, the polkit agent and the
  # portal setup, and registers niri as a session on whichever display
  # manager is active (SDDM), so it appears in the session picker at
  # login alongside Plasma and umbriel.
  programs.niri.enable = true;
}
