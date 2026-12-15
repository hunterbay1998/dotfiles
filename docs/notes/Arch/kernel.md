# Kernel

## Available kernels
| Kernel | Description |
|--------|-------------|
| `linux` | Standard Arch kernel |
| `linux-lts` | Long term support — more stable |
| `linux-zen` | Optimised for desktop performance |
| `linux-hardened` | Security focused |

Having `linux-lts` installed as well as your main kernel is a good backup: if an update breaks booting, pick LTS from the boot menu.

## Check which kernel is running
```bash
uname -r
```

## Install a kernel
```bash
sudo pacman -S linux-zen linux-zen-headers
```
Always install the matching `-headers` too. DKMS modules (like the NVIDIA driver) need them.

## List installed kernels
```bash
pacman -Q | grep '^linux'
```

## Add it to the bootloader
Check `/proc/cmdline` to see the kernel options you booted with. A new entry needs the same ones.
```bash
cat /proc/cmdline
```

### systemd-boot
systemd-boot doesn't find plain kernels by itself: each one needs an entry file in `/boot/loader/entries/`. Copy the existing one and change the file names:
```
title   Arch Linux (zen)
linux   /vmlinuz-linux-zen
initrd  /initramfs-linux-zen.img
options root=... rw
```
`sudo bootctl update` only updates systemd-boot itself, not your entries.

### GRUB
GRUB finds kernels automatically, but you have to regenerate its config:
```bash
sudo grub-mkconfig -o /boot/grub/grub.cfg
```

### Limine
Add an entry to `limine.conf` on the EFI partition (often `/boot/limine.conf` or `/boot/EFI/BOOT/limine.conf`). Copy an existing entry and change the file names:
```
/Arch Linux (zen)
    protocol: linux
    path: boot():/vmlinuz-linux-zen
    module_path: boot():/initramfs-linux-zen.img
    cmdline: root=... rw
```
- `path` — the kernel file
- `module_path` — its initramfs
- `cmdline` — kernel options. Copy them exactly or it won't boot.

## Remove a kernel
```bash
sudo pacman -R linux-zen linux-zen-headers
```
Then remove its boot entry (systemd-boot/Limine) or regenerate the config (GRUB), or you'll have a menu entry that won't boot. Never remove the only kernel you have.
