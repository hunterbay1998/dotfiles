# LUKS

LUKS encrypts a whole partition. Without the passphrase the data is unreadable, so a lost or stolen drive is safe. The tool for it is `cryptsetup`.

How it works: the encrypted partition is locked. You **open** it with your passphrase, which creates an unlocked version under `/dev/mapper/name`. You format and mount that, never the raw partition.

## Install
```bash
sudo pacman -S cryptsetup
```
It's already there if you used `archinstall` with encryption.

## Check if a partition is encrypted
```bash
lsblk -f
```
Encrypted partitions show `crypto_LUKS` as the filesystem type. Once unlocked, the `/dev/mapper` device appears underneath it.

## Encrypt a new partition
**This wipes the partition.** Check the name with `lsblk` first.
```bash
sudo cryptsetup luksFormat /dev/sdX1
```
Type `YES` in capitals to confirm, then set a passphrase.

## Open (unlock)
```bash
sudo cryptsetup open /dev/sdX1 mydrive
```
- `mydrive` — any name you like. The unlocked drive appears as `/dev/mapper/mydrive`.

## Format and mount it (first time only)
```bash
sudo mkfs.ext4 /dev/mapper/mydrive
sudo mkdir -p /mnt/mydrive
sudo mount /dev/mapper/mydrive /mnt/mydrive
```
After the first time, just open and mount. See [[mounting]].

## Close (lock)
```bash
sudo umount /mnt/mydrive
sudo cryptsetup close mydrive
```
Unmount first, or it will say the device is busy.

## Check status
```bash
sudo cryptsetup status mydrive
```
Shows whether it's open, the cipher, and which partition it's on.

## Show header info
```bash
sudo cryptsetup luksDump /dev/sdX1
```
Shows the LUKS version and which key slots are in use.

## Passphrases (key slots)
LUKS has several key slots, so a drive can have more than one passphrase. Any of them unlocks it.

### Add a passphrase
```bash
sudo cryptsetup luksAddKey /dev/sdX1
```
Asks for an existing passphrase first, then the new one. A good way to have a backup passphrase.

### Change a passphrase
```bash
sudo cryptsetup luksChangeKey /dev/sdX1
```

### Remove a passphrase
```bash
sudo cryptsetup luksRemoveKey /dev/sdX1
```
Enter the passphrase you want removed. Don't remove the last one — the data is gone forever.

## Back up the header
```bash
sudo cryptsetup luksHeaderBackup /dev/sdX1 --header-backup-file luks-header.img
```
If the header at the start of the partition gets damaged, your passphrase won't work anymore and the data is lost. Keep this file somewhere **off** the drive (USB stick, another machine). Anyone with the file and an old passphrase can unlock the drive, so keep it safe.

Restore it with:
```bash
sudo cryptsetup luksHeaderRestore /dev/sdX1 --header-backup-file luks-header.img
```

## Encrypted root: unlocking at boot
If your root partition is encrypted, the initramfs has to ask for the passphrase before the system can start. Two parts need setting up.

### 1. mkinitcpio hook
In `/etc/mkinitcpio.conf`, add `encrypt` after `block` and before `filesystems`:
```
HOOKS=(base udev autodetect microcode modconf kms keyboard keymap consolefont block encrypt filesystems fsck)
```
`keyboard` and `keymap` must come before `encrypt` so you can type the passphrase. If you use [[plymouth]], put `plymouth` before `encrypt`.

If your HOOKS use `systemd` instead of `udev`, use `sd-encrypt` instead of `encrypt`.

Rebuild:
```bash
sudo mkinitcpio -P
```

### 2. Kernel options
Find the UUID of the **encrypted** partition (the `crypto_LUKS` one, not the mapper):
```bash
lsblk -f
```
Add to your kernel options (see [[kernel]] for where they go):

For the `encrypt` hook:
```
cryptdevice=UUID=your-uuid:root root=/dev/mapper/root
```

For `sd-encrypt`:
```
rd.luks.name=your-uuid=root root=/dev/mapper/root
```
`root` after the UUID is the mapper name. It has to match the `root=` part.

## Unlock a second drive automatically at boot
Use a keyfile stored on the (already encrypted) root drive, so you don't have to type a second passphrase.

Make a keyfile and add it to the drive:
```bash
sudo mkdir -p /etc/cryptsetup-keys.d
sudo dd if=/dev/urandom of=/etc/cryptsetup-keys.d/mydrive.key bs=512 count=4
sudo chmod 600 /etc/cryptsetup-keys.d/mydrive.key
sudo cryptsetup luksAddKey /dev/sdX1 /etc/cryptsetup-keys.d/mydrive.key
```

Add a line to `/etc/crypttab`:
```
mydrive  UUID=your-uuid  /etc/cryptsetup-keys.d/mydrive.key  nofail
```

Then add the mount to [[fstab]] using `/dev/mapper/mydrive`:
```
/dev/mapper/mydrive  /mnt/mydrive  ext4  defaults,nofail  0  2
```

## Notes
- Encryption only protects the drive while it's **off** or locked. Once unlocked, files are readable like normal.
- If you forget every passphrase and have no header backup, the data can't be recovered.
- To unlock an encrypted system from a live USB, see [[chroot]].
