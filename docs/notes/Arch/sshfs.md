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
user@serveraddress:/remote/path /home/youruser/server fuse.sshfs defaults,_netdev,nofail,IdentityFile=/home/youruser/.ssh/id_ed25519,allow_other 0 0
```
- Use full paths. fstab mounts as root at boot, so `~` won't work.
- `IdentityFile` points at your SSH key, because root doesn't have it.
- `allow_other` lets your user see the files, since root mounted them. It needs `user_allow_other` uncommented in `/etc/fuse.conf`.
- `nofail` lets the system boot if the server is down.
