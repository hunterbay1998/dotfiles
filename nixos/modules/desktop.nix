_:

{
  services = {
    # Login screen only. No desktop environment: niri is the session,
    # and it registers itself from nixos/modules/niri.nix.
    displayManager.sddm.enable = true;
    displayManager.sddm.wayland.enable = true;

    xserver.xkb.layout = "gb";
  };
}
