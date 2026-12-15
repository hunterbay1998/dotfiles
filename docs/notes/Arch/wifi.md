# Wifi

## Check connection status
```bash
nmcli
```

## List available networks
```bash
nmcli device wifi list
```

## Connect to a network
```bash
nmcli device wifi connect "NetworkName" --ask
```
`--ask` prompts for the password. Typing `password "..."` on the command line saves it in your shell history.

## Disconnect
```bash
nmcli device disconnect wlan0
```
Your wifi card may not be called `wlan0`. `nmcli device` shows its real name.

## Show saved connections
```bash
nmcli connection show
```

## Enable/disable wifi
```bash
nmcli radio wifi on
nmcli radio wifi off
```

## Check your IP address
```bash
ip addr
```

## Troubleshooting
### Wifi is off / no networks listed
```bash
rfkill list
```
If it says `Soft blocked: yes`, unblock it:
```bash
rfkill unblock wifi
```
`Hard blocked: yes` means a physical switch or a function key (often Fn + a wifi icon) turned it off.

### NetworkManager isn't running
```bash
systemctl status NetworkManager
sudo systemctl enable --now NetworkManager
```
Only run one network manager. If `iwd` or `systemd-networkd` are also enabled they can fight over the card.

### Wifi card not found at all
```bash
lspci -k | grep -A3 -i network
```
Shows your wifi card and `Kernel driver in use`. If there's no driver line, you may need firmware: make sure `linux-firmware` is installed and reboot.

### Saved network won't connect (e.g. after changing the password)
Delete it and connect again:
```bash
nmcli connection delete "NetworkName"
nmcli device wifi connect "NetworkName" --ask
```

### Check the logs
```bash
journalctl -b -u NetworkManager
```
