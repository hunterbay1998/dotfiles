#!/usr/bin/env bash
# Launches the update.sh kitty terminal, then resizes it to 600x600.
# niri's window rule floats/opens it, but doesn't honor kitty's
# requested pixel size for floating windows, so size it via IPC instead.

kitty -T update.sh -e "$HOME/.local/bin/update.sh" &

for _ in $(seq 1 40); do
    if niri msg windows 2>/dev/null | grep -q '"update.sh"'; then
        break
    fi
    sleep 0.05
done

niri msg action set-window-width "600" >/dev/null 2>&1
niri msg action set-window-height "400" >/dev/null 2>&1
