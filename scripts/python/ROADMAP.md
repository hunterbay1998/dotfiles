# Control panel roadmap

Each item is a script in this folder, so it shows up in the Mod+S menu automatically.
Shared code: `ui.py` (fzf wrapper, notify, confirm, Ctrl-C-safe runner) and
`niricfg.py` (validated edits to the niri config). Both are non-executable on purpose,
so they don't appear in the menu.

## Done
- [x] drives: mount, unmount, open in yazi, eject
- [x] nvpn: NordVPN locations, favourites, settings
- [x] update: pacman, AUR, Flatpak, with snapper snapshots
- [x] services: systemctl start/stop/enable, logs per service
- [x] logs: journalctl errors, boots, search, follow
- [x] wifi: scan, connect, forget, hidden networks
- [x] bluetooth: connect, pair, remove, battery
- [x] sound: volume (←/→), mute, output/input device, per-app volume, card profiles
- [x] display: resolution, refresh, scale, rotation, position, VRR; auto-revert in 15s; save to niri config
- [x] status header: Wi-Fi, VPN, battery, Bluetooth, mute, failed services, pending updates
- [x] input: keyboard layouts, key repeat, touchpad and mouse settings (niri config)
- [x] battery: power profile, battery health, charging mode (Long life ≈ 80%), keep after reboot
- [x] brightness: screen, keyboard light, night light schedule/now/warmth, Do Not Disturb, caffeine
- [x] defaults: browser, file manager, editor, image/video/music/PDF viewers, email
- [x] appearance: wallpaper picker with image previews, dark/light, colour scheme, niri gaps/border, bar
- [x] startup: niri `spawn-at-startup` entries on/off, add, remove, run now
- [x] clock: time zone search with world clock preview, NTP
- [x] sysinfo: CPU, GPU, memory, disks, network, temperatures; copy to clipboard
- [x] snapshots: browse snapper snapshots, see changed files, create, delete
- [x] ssh: connect to saved/known hosts, save hosts to ~/.ssh/config, send your key, copy/make keys, SSH server on/off (+ ufw)
- [x] samba: find servers, mount shares under ~/Network (mount.cifs), open in yazi, share a folder from this laptop (+ ufw)
- [x] search everything: the control menu searches every page's settings (each page's `SEARCH` list) and opens the page with that row picked out
- [x] packages: search/install repo + AUR (Tab for several), installed-by-you, orphans, history, cache cleanup, Flatpak
- [x] dotfiles: git status with diff preview, stage/unstage in place, commit, push, pull (ff-only), discard, log

## Ideas for later
- [ ] **printers** (CUPS): there's an HP OfficeJet on your Wi-Fi
- [ ] **firewall** (`ufw`): status, rules, on/off
- [ ] **phone** (`kdeconnect-cli`): ping, ring, send files
- [ ] **groups in the control menu**: e.g. Network / Hardware / Look & feel / System, once the list gets long
- [ ] **hotkeys into scripts**: `control.py sound` so niri can bind straight to one page
- [ ] **cleanup in update**: orphaned packages (`pacman -Qdtq`), old package cache (needs pacman-contrib)
- [ ] remove `cool-scripts/sound.sh`, `wifi.sh` and `server.sh` (replaced by sound.py, wifi.py, ssh.py)
- [ ] install `gvfs-smb` to mount shares without sudo (samba.py could switch to `gio mount`)
- [ ] **scenes**: one-pick presets (Gaming, Battery saver, Presenting) that change several settings at once
- [ ] **Quickshell front end**: keep Python as the back end (`--rows` / `--press` as JSON on every page), draw the panel in QML
- [ ] more pages: keybinds cheatsheet, windows, processes, disk usage, clipboard/screenshots, timers

## Not tested by hand yet
- Wi-Fi/Bluetooth connect, pair and forget; sound device/profile switching
- Display changes on a real second monitor; the 15s auto-revert with a real mode change
- Appearance wallpaper previews (need a kitty window); snapshots listing (needs sudo)
- Battery charging-mode change and the keep-after-reboot file (need sudo)
- SSH connect / ssh-copy-id / server toggle; Samba mounting and sharing (need a host, a share, or sudo)
