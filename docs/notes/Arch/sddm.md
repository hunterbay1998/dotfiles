# SDDM

SDDM is a login screen (display manager) — the graphical screen where you pick a user and session and type your password. It supports Wayland sessions and custom themes.

Other login managers: `gdm` (GNOME), `lightdm`, `greetd` (minimal, runs any greeter), `ly` (terminal-style). Only one can be enabled at a time.

## Check which login manager is enabled
```bash
systemctl is-enabled sddm gdm lightdm greetd ly
```

## Install
```bash
sudo pacman -S sddm
```

## Enable
```bash
sudo systemctl enable sddm
```
If you're switching from another login manager, disable that one first:
```bash
sudo systemctl disable gdm   # or lightdm, greetd, ly
```
Reboot to reach the login screen. See [[systemd]].

## Choosing a session
Wayland compositors (Hyprland, niri, Sway etc.) put a session file in `/usr/share/wayland-sessions/`. Pick the one you want from the session menu on the login screen (bottom-left in most themes).

### Hyprland: uwsm
For proper systemd user session management, environment variables and autostart, install `uwsm` and pick the **Hyprland (uwsm-managed)** session instead.
```bash
sudo pacman -S uwsm
```

## Configuration
Settings go in files in `/etc/sddm.conf.d/`:
```bash
sudo mkdir -p /etc/sddm.conf.d
sudo nano /etc/sddm.conf.d/10-settings.conf
```
Example:
```ini
[General]
Numlock=on

[Theme]
Current=breeze
```
- `Numlock=on` — number lock on at the login screen
- `Current` — the theme to use (its folder name)

## Themes
Themes live in `/usr/share/sddm/themes/`. List them:
```bash
ls /usr/share/sddm/themes/
```

### Install a theme
Examples from the repos and AUR:
- `archlinux-themes-sddm`
- `sddm-sugar-candy-git`
- `catppuccin-sddm-theme-mocha`

Install with pacman or [[paru]], then set `Current=theme-name` in your config file.

### Preview a theme without logging out
```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/breeze
```

### Change the background
Create `theme.conf.user` inside the theme's folder. It overrides the theme's settings and survives updates:
```ini
# /usr/share/sddm/themes/your-theme/theme.conf.user
[General]
background=/path/to/wallpaper.jpg
```
The image must be somewhere SDDM can read, like `/usr/share/backgrounds/`, not your home folder.

## Troubleshooting
### Check the logs
```bash
journalctl -b -u sddm
```
See [[journalctl]].

### Black screen or login screen doesn't appear
- Switch to a text console with `Ctrl+Alt+F2`, log in, and check the logs above.
- Make sure only one login manager is enabled.
- NVIDIA: make the driver load early by adding `nvidia nvidia_modeset nvidia_uvm nvidia_drm` to `MODULES=()` in `/etc/mkinitcpio.conf`, then `sudo mkinitcpio -P`.

### Logs in then goes straight back to the login screen
The session crashed. Usually a broken compositor config or missing package. Log in on a text console (`Ctrl+Alt+F2`) and start the compositor by hand (e.g. `Hyprland`, `niri`) to see the error.

### Theme not showing
Check the `Current=` name matches the folder in `/usr/share/sddm/themes/` exactly. Some themes need extra Qt packages — check the theme's AUR page.
