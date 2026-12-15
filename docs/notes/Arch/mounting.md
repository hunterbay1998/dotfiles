# Mounting Drives

## See all drives
```bash
lsblk
```
Lists all drives and partitions. Look for names like `sda`, `sdb`, `nvme0n1`.

## Mount a drive
```bash
sudo mount /dev/sdX1 /mnt
```
Replace `sdX1` with your partition (e.g. `sda1`). The folder `/mnt` is where you access it.

## Unmount a drive
```bash
sudo umount /mnt
```

## Create a mount point
```bash
sudo mkdir /mnt/myDrive
sudo mount /dev/sdX1 /mnt/myDrive
```
A mount point is just a folder where the drive shows up.

## Check what's mounted
```bash
lsblk -f
```
Shows drives, partitions, and their filesystems.

## Mount automatically on boot
See [[fstab]].

## Mount a USB stick without sudo
File managers like Nautilus mount USB drives with one click. From the terminal:
```bash
udisksctl mount -b /dev/sdX1
udisksctl unmount -b /dev/sdX1
```
It mounts under `/run/media/yourusername/`. Needs `udisks2`.

## Troubleshooting
### "target is busy" when unmounting
Something is still using the drive — an open file, or a terminal sitting in the folder. Find what:
```bash
sudo lsof +f -- /mnt/myDrive
```
Close it and try again. `cd` out of the folder if your terminal is in it.

### "wrong fs type" or "unknown filesystem type"
The tools for that filesystem aren't installed:
```bash
sudo pacman -S ntfs-3g      # Windows NTFS drives
sudo pacman -S exfatprogs   # exFAT (most big USB sticks / SD cards)
sudo pacman -S dosfstools   # FAT32
```
Check the type with `lsblk -f`.

### Mounted but can't write to it
The files belong to root. See [[permissions]].

### NTFS drive mounts read-only
Usually Windows "Fast Startup" left it in a half-shut-down state. Boot Windows, turn off Fast Startup in Power Options, and shut down fully.

### Encrypted drive
Unlock it first, then mount the `/dev/mapper` device. See [[luks]].
