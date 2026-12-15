# Journalctl

Journalctl reads the system logs, including everything that scrolls past during boot. Use it to see red `FAILED` messages you missed. For starting/stopping services see [[systemd]].

## Boot errors (the red FAILED text)

### List services that failed
```bash
systemctl --failed
```

### All errors from this boot
```bash
journalctl -b -p err
```

### Errors from the previous boot
```bash
journalctl -b -1 -p err
```
`-1` = last boot, `-2` = the one before that, etc. Useful after a crash or freeze.

### Why a service failed
```bash
systemctl status servicename
journalctl -b -u servicename
```
`status` shows the state plus the last few log lines. `journalctl -u` shows the whole log for that service.

### Clear the failed list
```bash
sudo systemctl reset-failed
```
Only clears the red marks. It doesn't fix anything.

### Usually harmless boot errors
- `ACPI BIOS Error`: bugs in the motherboard/laptop firmware. Common and usually harmless.
- `NVRM: No NVIDIA GPU found` on a laptop with two GPUs: the NVIDIA GPU is powered down while the integrated graphics are in use.
- `Failed to start ... TPM ...` units: newer systemd TPM features can fail on some firmware. If you don't use the TPM (e.g. for unlocking disks), these don't affect anything.

If an error only started after an update, search the exact message on the Arch forums or wiki before ignoring it.

## Reading logs

### Show all logs (oldest first)
```bash
journalctl
```

### Newest first
```bash
journalctl -r
```

### Last 50 lines
```bash
journalctl -n 50
```

### Follow logs live (like tail -f)
```bash
journalctl -f
journalctl -f -u servicename   # just one service
```

### This boot only
```bash
journalctl -b
```

### List all saved boots
```bash
journalctl --list-boots
```

### Kernel messages only (like dmesg)
```bash
journalctl -k
```

### User services
```bash
journalctl --user -u servicename
```

## Filtering

### By priority
```bash
journalctl -p warning
```
Levels: `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug`. Shows that level and anything worse.

### By time
```bash
journalctl --since "1 hour ago"
journalctl --since today
journalctl --since "2026-09-28 20:00" --until "2026-09-28 22:00"
```

### Search for a word
```bash
journalctl -b | grep -i word
```

### Without the pager
```bash
journalctl -b -p err --no-pager
```
The pager is the scrolling view. Press `q` to quit it, `/` to search, `G` to jump to the end.

## Disk space

### How much space logs use
```bash
journalctl --disk-usage
```

### Shrink old logs
```bash
sudo journalctl --vacuum-time=2weeks
sudo journalctl --vacuum-size=500M
```
