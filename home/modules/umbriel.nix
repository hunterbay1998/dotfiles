{ inputs, ... }:

{
  imports = [
    inputs.umbriel.homeModules.default
  ];

  programs.umbriel.enable = true;

  # Umbriel's own multi-file [include] structure, carried over from the
  # Arch setup (main branch, .config/umbriel/). keybinds.toml has the
  # noctalia-shell/luciole-dependent binds commented out for now.
  home.file = {
    ".config/umbriel/config.toml".source = ./umbriel-config/config.toml;
    ".config/umbriel/display.toml".source = ./umbriel-config/display.toml;
    ".config/umbriel/appearance.toml".source = ./umbriel-config/appearance.toml;
    ".config/umbriel/keybinds.toml".source = ./umbriel-config/keybinds.toml;
    ".config/umbriel/rules.toml".source = ./umbriel-config/rules.toml;
  };
}
