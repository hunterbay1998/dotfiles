#!/usr/bin/env bash
# Starter for a fresh Arch install: installs Python if it's missing, then runs
# install.py with whatever options you pass (e.g. ./install.sh --dry-run).
set -e
if ! command -v python3 >/dev/null; then
    echo "Installing Python..."
    sudo pacman -S --needed --noconfirm python
fi
exec python3 "$(dirname "$(readlink -f "$0")")/install.py" "$@"
