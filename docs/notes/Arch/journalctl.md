# Journalctl

Journalctl reads the system logs, including everything that scrolls past during boot. Use it to see red `FAILED` messages you missed. For starting/stopping services see [[systemd]].

## Boot log errors (the red FAILED text)

## List services that failed
```bash
systemctl --failed
```

## All errors from this boot
```bash
journalctl -b -p err
```

## Errors from the previous boot
```bash
journalctl -b -1 -p err
```
`-1` = last boot, `-2` = the one before that, etc.

## Full log for one service
```bash
journalctl -b -u servicename
```

## Why a service failed
```bash
systemctl status servicename
```
Shows the state plus the last few log lines.

## Clear the failed list
```bash
sudo systemctl reset-failed
```
Only clears the red marks. It doesn't fix anything.

## Journalctl

## Show all logs (oldest first)
```bash
journalctl
```

## Show newest logs first
```bash
journalctl -r
```

## Show the last 50 lines
```bash
journalctl -n 50
```

## Follow logs live (like tail -f)
```bash
journalctl -f
```

## Follow one service live
```bash
journalctl -f -u servicename
```

## Logs from this boot only
```bash
journalctl -b
```

## List all saved boots
```bash
journalctl --list-boots
```

## Kernel messages only (like dmesg)
```bash
journalctl -k
```

## Filter by priority
```bash
journalctl -p warning
```
Levels: `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug`. Shows that level and anything worse.

## Filter by time
```bash
journalctl --since "1 hour ago"
journalctl --since today
journalctl --since "2026-09-28 20:00" --until "2026-09-28 22:00"
```

## Search logs for a word
```bash
journalctl -b | grep -i word
```

## Print without the pager
```bash
journalctl -b -p err --no-pager
```
The pager is the scrolling view. Press `q` to quit it, `/` to search, `G` to jump to the end.

## Check how much space logs use
```bash
journalctl --disk-usage
```

## Shrink old logs
```bash
sudo journalctl --vacuum-time=2weeks
sudo journalctl --vacuum-size=500M
```

## More systemctl

## Check if a service is running / enabled
```bash
systemctl is-active servicename
systemctl is-enabled servicename
```

## List all services (including stopped)
```bash
systemctl list-units --type=service --all
```

## List services set to start on boot
```bash
systemctl list-unit-files --state=enabled
```

## Show a service's config file
```bash
systemctl cat servicename
```

## Reload after editing a service file
```bash
sudo systemctl daemon-reload
```

## Stop a service from ever starting
```bash
sudo systemctl mask servicename
sudo systemctl unmask servicename
```
Stronger than `disable`. Nothing can start it until you unmask it.

## User services (no sudo)
```bash
systemctl --user status servicename
journalctl --user -u servicename
```

## Boot time breakdown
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

## Known boot errors on this laptop (legion5)
- `Failed to start Early TPM SRK Setup`, `TPM NvPCR Product ID Measurement`, and `TPM NvPCR Measurement of User Record`: new TPM measurement features in systemd 262 fail with `No such file or directory`. The TPM itself works (SRK is saved). Harmless for normal use.
- `ACPI BIOS Error`: bugs in the laptop firmware. Harmless.
- `NVRM: No NVIDIA GPU found`: the NVIDIA GPU is powered down while the AMD graphics are in use. Harmless.
