# Placeholder. On the desktop machine, boot the NixOS installer and run
# `nixos-generate-config --show-hardware-config > hardware-configuration.nix`,
# then overwrite this file with that output before building the `desktop`
# flake output (see nixos/hosts/legion5/hardware-configuration.nix for what
# a real one looks like).
throw "nixos/hosts/desktop/hardware-configuration.nix is still the placeholder — replace it with the output of nixos-generate-config on the desktop machine"
