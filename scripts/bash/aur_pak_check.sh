#!/usr/bin/env bash
set -euo pipefail

choice=$(printf "Package counts\nList AUR packages\nCheck orphan packages\nQuit" | fzf --height=10 --prompt="Action > ")

case "$choice" in
    "Package counts")
        echo "Native: $(pacman -Qn | wc -l)"
        echo "AUR:    $(pacman -Qm | wc -l)"
        ;;
    "List AUR packages")
        pacman -Qm || echo "None"
        ;;
    "Check orphan packages")
        pacman -Qdtq || echo "No orphans found"
        ;;
    *)
        exit 0
        ;;
esac

