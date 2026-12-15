# Chroot (fixing a system that won't boot)

If Arch won't boot (a broken update, a bad fstab, a missing initramfs), boot from the Arch install USB and **chroot** into your installed system. Chroot makes the terminal act as if you'd booted your own install, so you can run `pacman`, `mkinitcpio` etc. on it.

## 1. Boot the install USB
Write the ISO with [[dd]], boot from it, and you'll get a root shell.

## 2. Get online (if you need pacman)
Ethernet usually just works. For wifi, the live USB uses `iwctl`:
```bash
iwctl
```
Inside iwctl:
```bash
device list                         # find your wifi device, e.g. wlan0
station wlan0 scan
station wlan0 get-networks
station wlan0 connect "NetworkName" # asks for the password
exit
```
Check it worked:
```bash
ping -c 3 archlinux.org
```

## 3. Find your partitions
```bash
lsblk -f
```
Look for:
- the **root** partition (ext4/btrfs, or `crypto_LUKS` if encrypted)
- the **EFI** partition (small, `vfat`)

## 4. Unlock it (encrypted drives only)
```bash
cryptsetup open /dev/nvme0n1p2 root
```
Your root is now `/dev/mapper/root`. See [[luks]].

## 5. Mount everything
### Normal root partition
```bash
mount /dev/nvme0n1p2 /mnt
```
Use `/dev/mapper/root` instead if you unlocked it in step 4.

### btrfs with subvolumes
Most btrfs installs put root in a subvolume called `@`. Mount that, not the top level:
```bash
mount -o subvol=@ /dev/mapper/root /mnt
mount -o subvol=@home /dev/mapper/root /mnt/home
```
Not sure of the names? Mount the top level and look:
```bash
mount /dev/mapper/root /mnt
btrfs subvolume list /mnt
umount /mnt
```

### EFI partition
```bash
mount /dev/nvme0n1p1 /mnt/boot
```
Check your own `/mnt/etc/fstab` for where it goes. Some installs use `/mnt/efi` or `/mnt/boot/efi` instead.

## 6. Chroot in
```bash
arch-chroot /mnt
```
The prompt changes. Everything you run now happens on your installed system. You're root, so no `sudo` needed.

## 7. Common fixes
### Update broke something / interrupted update
```bash
pacman -Syu
```

### Rebuild the initramfs
```bash
mkinitcpio -P
```
Fixes "unable to find root device" or a missing `initramfs-linux.img`.

### Reinstall the kernel
```bash
pacman -S linux
```
If `/boot` was empty or the kernel file is missing. Make sure the EFI partition is mounted first or it installs to the wrong place.

### Broken fstab
```bash
nano /etc/fstab
```
Comment out a bad line with `#`. See [[fstab]].

### Roll back a bad package
```bash
pacman -U /var/cache/pacman/pkg/packagename-oldversion.pkg.tar.zst
```
See [[pacman]].

### Reset a forgotten password
```bash
passwd yourusername
```

### Reinstall the bootloader
- systemd-boot: `bootctl install`
- GRUB: `grub-install --target=x86_64-efi --efi-directory=/boot --bootloader-id=GRUB` then `grub-mkconfig -o /boot/grub/grub.cfg`

## 8. Leave and reboot
```bash
exit
umount -R /mnt
reboot
```
Take the USB out when the screen goes black.

## See what went wrong last boot
From inside the chroot you can read the broken system's logs. The live USB's boot isn't in them, so list the boots and pick the last one by its ID:
```bash
journalctl --list-boots
journalctl -b BOOT_ID -p err
```
See [[journalctl]].
