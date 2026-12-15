# Commands

Quick one-liners for checking on the system. Most don't need sudo.

## Disks and space
```bash
lsblk              # drives and partitions
lsblk -f           # same, with filesystems and UUIDs
df -h              # free space on each mounted drive
du -sh folder      # size of a folder
du -sh * | sort -h # size of everything here, biggest last
```
`-h` = human readable (GB/MB instead of bytes). See [[mounting]].

## Memory and CPU
```bash
free -h            # RAM and swap used / free
nproc              # number of CPU threads
lscpu              # CPU details
uptime             # how long since boot, and load
btop               # live monitor (q to quit)
```

## Hardware
```bash
lspci              # PCI devices (GPU, wifi card, etc.)
lspci -k           # same, plus which driver each one uses
lsusb              # USB devices
sensors            # temperatures (needs lm_sensors)
```

## System info
```bash
uname -r           # kernel version
hostnamectl        # hostname, OS, kernel
cat /etc/os-release
fastfetch          # the pretty version
```

## Processes
```bash
ps aux | grep name # find a process and its PID
pgrep -a name      # same, shorter
kill PID           # ask it to close
kill -9 PID        # force it to close
pkill name         # kill by name
```
Try plain `kill` first. `-9` doesn't let the program clean up.

## Network
```bash
ip a               # network interfaces and IP addresses
ip r               # routes (your gateway / router)
ping -c 3 archlinux.org   # check you're online
ss -tulpn          # what's listening on which port
```
See [[wifi]] and [[ssh]].

## Users
```bash
whoami             # your username
id                 # your user ID and groups
groups             # just your groups
who                # who's logged in
```
See [[permissions]].

## Files
```bash
find . -name "*.txt"       # find files by name
grep -rn "text" folder/    # search inside files
file something             # what type of file it is
stat something             # size, owner, dates
ln -s target linkname      # make a symlink
tar -xf archive.tar.gz     # extract a tar archive
```
See [[sed]] for editing files from the terminal.

## Logs
```bash
journalctl -b -p err       # errors this boot
dmesg | tail               # recent kernel messages (may need sudo)
systemctl --failed         # services that failed
```
See [[journalctl]] and [[systemd]].

## History
```bash
history            # previous commands
!!                 # run the last command again
sudo !!            # run the last command again with sudo
Ctrl+R             # search history as you type
```
