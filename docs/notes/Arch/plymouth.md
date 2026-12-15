# Plymouth

Plymouth is the boot splash screen — shows an animation while the system boots and during LUKS decryption.

## Install
```bash
sudo pacman -S plymouth
```

## Set a theme
```bash
plymouth-set-default-theme                # show the current theme
plymouth-set-default-theme -l             # list available themes
sudo plymouth-set-default-theme -R bgrt   # set a theme and rebuild initramfs
```
`-R` rebuilds the initramfs for you. Without it, run `sudo mkinitcpio -P` afterwards.

## Add plymouth to mkinitcpio hooks
Edit `/etc/mkinitcpio.conf`. `plymouth` goes after `kms` and **before** `encrypt`, so Plymouth shows the LUKS password prompt. Example:
```
HOOKS=(base udev autodetect microcode modconf kms keyboard keymap consolefont block plymouth encrypt filesystems fsck)
```
Then rebuild:
```bash
sudo mkinitcpio -P
```

## Add splash to the kernel options
Add `splash` (and usually `quiet`) to your kernel options. Where they go depends on the bootloader (see [[kernel]]):

systemd-boot — the `options` line in `/boot/loader/entries/arch.conf`:
```
options root=... rw quiet splash
```

GRUB — `GRUB_CMDLINE_LINUX_DEFAULT` in `/etc/default/grub`, then regenerate the config:
```bash
sudo grub-mkconfig -o /boot/grub/grub.cfg
```

Limine — the `cmdline:` line of each entry in `limine.conf`:
```
cmdline: root=... rw quiet splash
```
Check it's there after a reboot:
```bash
cat /proc/cmdline
```
