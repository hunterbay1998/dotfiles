# Systemd

Systemd manages services on Arch — things like bluetooth, networking, and apps that run in the background. To read their logs see [[journalctl]].

## Start, stop, restart
```bash
sudo systemctl start servicename
sudo systemctl stop servicename
sudo systemctl restart servicename
```
These only last until the next reboot. To make it start every boot, enable it.

## Enable / disable on boot
```bash
sudo systemctl enable servicename
sudo systemctl disable servicename
```

## Enable and start at the same time
```bash
sudo systemctl enable --now servicename
```
`disable --now` does the reverse: stops it and turns it off at boot.

## Check status
```bash
systemctl status servicename
```
Shows whether it's running, enabled, and the last few log lines. No sudo needed.

## Check if a service is running / enabled
```bash
systemctl is-active servicename
systemctl is-enabled servicename
```
Short yes/no answers. Handy in scripts.

## List services
```bash
systemctl list-units --type=service              # running
systemctl list-units --type=service --all        # including stopped
systemctl list-unit-files --state=enabled        # set to start on boot
systemctl --failed                               # failed
```

## Stop a service from ever starting
```bash
sudo systemctl mask servicename
sudo systemctl unmask servicename
```
Stronger than `disable`. Nothing can start it until you unmask it.

## Service files
### Show a service's config
```bash
systemctl cat servicename
```

### Override settings without editing the original
```bash
sudo systemctl edit servicename
```
Opens an empty override file. Only put the lines you want to change in it. Package updates won't overwrite it.

### Reload after editing a service file
```bash
sudo systemctl daemon-reload
```

## User services (no sudo)
Services that run as you, not root — started when you log in.
```bash
systemctl --user status servicename
systemctl --user enable --now servicename
```
User service files go in `~/.config/systemd/user/`.

## Timers
Timers are systemd's version of cron: they run a service on a schedule.
```bash
systemctl list-timers
```
Shows every timer, when it last ran and when it runs next.

## Boot time
```bash
systemd-analyze
systemd-analyze blame
```
`blame` lists which services slowed down boot.

## Power
```bash
systemctl reboot
systemctl poweroff
systemctl suspend
```
