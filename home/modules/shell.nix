{ config, pkgs, ... }:

{
  home = {
    # ~/.local/bin on PATH (home-manager dedupes automatically)
    sessionPath = [ "${config.home.homeDirectory}/.local/bin" ];

    sessionVariables = {
      EDITOR = "nvim";
      VISUAL = "nvim";
      SUDO_EDITOR = "nvim";

      # bat ships no Tokyo Night theme; TwoDark is a built-in that sits well on #1a1b26.
      BAT_THEME = "TwoDark";

      FZF_DEFAULT_COMMAND = "fd --type f --hidden --exclude .git";
      FZF_DEFAULT_OPTS = ''
        --height 40% --layout=reverse --border
        --bind alt-j:down,alt-k:up
        --color=bg+:#292e42,bg:#1a1b26,spinner:#bb9af7,hl:#7aa2f7
        --color=fg:#c0caf5,header:#7aa2f7,info:#7dcfff,pointer:#bb9af7
        --color=marker:#9ece6a,fg+:#c0caf5,prompt:#7aa2f7,hl+:#7aa2f7
      '';

      # Tokyo Night comment grey, for the autosuggestion ghost text
      ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE = "fg=#565f89";

      # zoxide's doctor flags its init line not being textually last in .zshrc
      # (home-manager puts our initContent after it). chpwd_functions only has
      # __zoxide_hook registered, so there's no real conflict - just silence it.
      _ZO_DOCTOR = "0";
    };
  };

  programs = {
    bat.enable = true;

    eza = {
      enable = true;
      enableZshIntegration = true;
      icons = "auto";
      git = true;
      extraOptions = [ "--group-directories-first" ];
    };

    fzf = {
      enable = true;
      enableZshIntegration = true;
    };

    zoxide = {
      enable = true;
      enableZshIntegration = true;
      options = [ "--cmd cd" ];
    };

    starship = {
      enable = true;
      enableZshIntegration = true;
    };

    zsh = {
      enable = true;

      enableCompletion = true;
      autosuggestion.enable = true;
      syntaxHighlighting.enable = true;
      historySubstringSearch.enable = true;

      history = {
        size = 50000;
        save = 50000;
        path = "${config.home.homeDirectory}/.histfile";
        ignoreAllDups = true;
        ignoreSpace = true;
        share = true;
        extended = true;
      };

      # fzf-tab has no native home-manager option; load it as a raw plugin.
      # home-manager sources plugins right after compinit, which is where it needs to be.
      plugins = [
        {
          name = "fzf-tab";
          src = pkgs.zsh-fzf-tab;
        }
      ];

      shellAliases = {
        rs = "command rsync --compress --verbose --human-readable --partial --progress";
        rsync = "rsync -av --info=progress2";

        # NixOS/home-manager equivalents of the old pacman aliases
        rebuild = "sudo nixos-rebuild switch --flake ~/dotfiles#$(hostname)";
        search = "nix search nixpkgs";
        installed = "home-manager packages";
        cleanup = "nix-collect-garbage -d";

        cat = "bat --paging=never";
        ls = "eza --icons=auto --group-directories-first";
        ll = "eza --icons=auto --group-directories-first -lah --git";
        lt = "eza --icons=auto --tree --level=2";
        df = "duf";
        top = "btop";

        gs = "git status";
        ga = "git add .";
        gc = "git commit -m";
        gp = "git push";
        gpl = "git pull";
        gl = "git log --oneline";
        gd = "git diff";

        c = "clear";
        "..." = "cd ../..";
        py = "python";
        reloadzsh = "exec zsh"; # fresh shell; `source ~/.zshrc` would load plugins twice
        zshgo = "$EDITOR ~/dotfiles/home/modules/shell.nix";
        suyazi = "sudo -E yazi";
        nvimkeys = "bat --style=plain -l md ~/dotfiles/.config/nvim/KEYBINDINGS.md";
        stowdots = ''cd ~/dotfiles && stow --ignore="packages" --ignore="README.md" --ignore="docs" .'';
      };

      initContent = ''
        # ─── rsync to server ──────────────────────────────────────────────────────
        rss() { rsync -ah --partial --info=progress2 "bailey@server:$1" "''${2:-.}" }

        # ─── File-type colours, used by eza fallback and the completion menu ──────
        [[ -z $LS_COLORS ]] && command -v dircolors >/dev/null && eval "$(dircolors -b)"
        zstyle ':completion:*' menu select
        zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
        zstyle ':completion:*' list-colors "''${(s.:.)LS_COLORS}"
        zstyle ':completion:*' group-name '''
        zstyle ':completion:*:descriptions' format '%F{#7aa2f7}%d%f'

        # ─── Behaviour ──────────────────────────────────────────────────────────
        setopt AUTO_CD                 # `..` or a bare dir name cds into it
        setopt AUTO_PUSHD              # keep a directory stack
        setopt PUSHD_IGNORE_DUPS
        setopt INTERACTIVE_COMMENTS    # allow # comments at the prompt
        setopt NO_BEEP

        # ─── Vi mode ──────────────────────────────────────────────────────────────
        bindkey -v                     # vi keys
        KEYTIMEOUT=1                   # 10ms Esc delay

        # Familiar shortcuts in Insert mode (Ctrl+R comes from fzf)
        bindkey -M viins '^A' beginning-of-line
        bindkey -M viins '^E' end-of-line
        bindkey -M viins '^?' backward-delete-char   # backspace past where Insert began
        bindkey -M viins '^H' backward-delete-char

        # Text objects: ci", da(, yi', etc.
        autoload -Uz select-bracketed select-quoted
        zle -N select-quoted
        zle -N select-bracketed
        for km in viopp visual; do
          for c in {a,i}''${(s..)^:-\'\"\`\|,./:\;=+@}; do
            bindkey -M $km $c select-quoted
          done
          for c in {a,i}''${(s..)^:-'()[]{}<>bB'}; do
            bindkey -M $km $c select-bracketed
          done
        done
        unset km c

        # Normal mode Ctrl+V: edit the command line in $VISUAL
        autoload -Uz edit-command-line
        zle -N edit-command-line
        bindkey -M vicmd '^V' edit-command-line

        # Cursor shape: block in Normal, beam in Insert.
        autoload -Uz add-zle-hook-widget
        _cursor_shape() {
          if [[ $KEYMAP == vicmd ]]; then echo -ne '\e[2 q'; else echo -ne '\e[6 q'; fi
        }
        add-zle-hook-widget zle-keymap-select _cursor_shape
        add-zle-hook-widget zle-line-init     _cursor_shape

        # ─── fzf-tab ────────────────────────────────────────────────────────────
        zstyle ':completion:*' menu no                      # fzf-tab replaces menu select
        zstyle ':completion:*:descriptions' format '[%d]'   # group names (fzf-tab drops colours)
        zstyle ':fzf-tab:*' use-fzf-default-opts yes        # Tokyo Night colours + alt-j/alt-k
        zstyle ':fzf-tab:*' switch-group '<' '>'            # flip between completion groups
        zstyle ':fzf-tab:complete:cd:*' fzf-preview 'eza -1 --color=always --icons=always $realpath'

        # NORMAL/INSERT modes, like the Umbriel fzf menus (control-panel/pages/ui.py).
        () {
          local keys='j,k,l,h,i'
          local normal=' Tab · NORMAL ' insert=' Tab · INSERT '
          local to_insert="show-input+unbind($keys)+change-list-label:$insert"
          local to_normal="hide-input+rebind($keys)+change-list-label:$normal"
          zstyle ':fzf-tab:*' fzf-flags --no-input --list-border=top --list-label="$normal" \
            --bind='j:down,k:up,h:abort,l:accept' \
            --bind="i:$to_insert" \
            --bind="esc:transform:[ \"\$FZF_INPUT_STATE\" = hidden ] && echo abort || echo '$to_normal'"
        }

        # Ctrl+F: fuzzy find a file and open it in Neovim (~/.local/bin/vf)
        _vf_widget() {
          zle push-line      # set aside whatever you'd typed
          BUFFER="vf"        # put `vf` on the command line
          zle accept-line    # run it, as if you pressed Enter
        }
        zle -N _vf_widget    # register the function as a key-bindable widget
        bindkey '^F' _vf_widget

        # Normal mode k/j for history-substring-search, matching the old setup
        bindkey -M vicmd 'k' history-substring-search-up
        bindkey -M vicmd 'j' history-substring-search-down

        # ─── Machine-specific settings, not committed to dotfiles ─────────────────
        [[ -f ~/.zshrc.local ]] && source ~/.zshrc.local
      '';
    };
  };
}
