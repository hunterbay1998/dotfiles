# Claude Code dropdown terminal

A terminal that slides down from the top of the screen with Claude Code running, toggled with **Super + `**. The session keeps running while it's hidden.

## Where it came from
On Omarchy (Hyprland) this is the "Quake console": a hidden special workspace that drops down, dims the screen and starts the default agent (Claude Code) the first time it opens.
- Config: `/usr/share/omarchy/default/hypr/qconsole.lua`
- Bind: `SUPER + grave` in `/usr/share/omarchy/default/hypr/bindings/tiling.lua`

It doesn't carry over to Niri, because Niri has no special workspaces.

## Niri version: kitty quick-access terminal
Kitty has a built-in dropdown terminal (`kitten quick-access-terminal`, kitty 0.42+). It works on Niri.

### Check kitty version
```bash
kitty --version
```

### Keybind
In `~/.config/niri/config.kdl`, inside `binds { }`:
```kdl
Mod+Grave { spawn "kitten" "quick-access-terminal" "claude"; }
```
Press it again to hide; the same Claude session comes back next time.

### Size and position
`~/.config/kitty/quick-access-terminal.conf`:
```
edge top
lines 25
background_opacity 0.95
hide_on_focus_loss no
```
- `lines`: height in lines of text
- `margin_left` / `margin_right`: narrow it into a centred panel like Omarchy's
- `hide_on_focus_loss yes`: hides when you click elsewhere

## Differences from Omarchy's
- Full width by default (use margins to narrow it)
- No dimming behind it
- Slide animation comes from Niri, so it may look a little different

## Not tested yet
Kitty wasn't installed on the Omarchy PC, so check this on the laptop first.
