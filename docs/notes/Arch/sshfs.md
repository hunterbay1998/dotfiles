
# SSHFS

SSHFS lets you mount a remote server's filesystem locally over SSH.

## Install
```bash
sudo pacman -S sshfs
```

## Mount a remote folder
```bash
sshfs user@serveraddress:/remote/path ~/local/folder
```

## Unmount
```bash
fusermount3 -u ~/local/folder
```
Arch's sshfs uses FUSE 3, so the command is `fusermount3`. Plain `fusermount` is from the old FUSE 2 and usually isn't installed.

If it says "Device or resource busy", something is still using the folder (an open file, or a terminal sitting in it). Close it, or do a lazy unmount, which detaches now and finishes once it's no longer in use:
```bash
fusermount3 -uz ~/local/folder
```

## Create a mount point first
```bash
mkdir ~/server
sshfs user@serveraddress:/srv ~/server
```

## Mount automatically on boot (fstab)
```
user@serveraddress:/remote/path /local/folder fuse.sshfs defaults,_netdev,auto 0 0
```
