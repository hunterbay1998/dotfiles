# Bluetooth

## Install
```bash
sudo pacman -S bluez bluez-utils blueman
```

## Enable and start
```bash
sudo systemctl enable --now bluetooth
```

## GUI
```bash
blueman-manager
```

## Terminal (bluetoothctl)
```bash
bluetoothctl
```

### Inside bluetoothctl
```bash
power on           # turn bluetooth on
scan on            # scan for devices
pair XX:XX:XX      # pair a device (use its MAC address)
connect XX:XX:XX   # connect to a device
trust XX:XX:XX     # auto connect in future
devices            # list known devices
exit               # quit
```

## Troubleshooting
### "No default controller available"
The bluetooth service isn't running, or bluetooth is blocked:
```bash
systemctl status bluetooth
rfkill list
rfkill unblock bluetooth
```

### Device won't pair
- Put the device in pairing mode first (usually hold its power or bluetooth button until a light flashes).
- If it was paired before, remove it and pair again:
```bash
bluetoothctl remove XX:XX:XX
```

### Headphones connect but no sound
Bluetooth audio goes through PipeWire. Make sure it's installed:
```bash
sudo pacman -S pipewire-pulse wireplumber
```
Then pick the headphones as the output in `pavucontrol`.

### Bluetooth off after every reboot
In `/etc/bluetooth/main.conf`, under `[Policy]`, set:
```
AutoEnable=true
```
Then `sudo systemctl restart bluetooth`.

### Check the logs
```bash
journalctl -b -u bluetooth
```
