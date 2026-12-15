# Pacman

## Install a package
```bash
sudo pacman -S packagename
```

## Remove a package
```bash
sudo pacman -R packagename
```

## Remove a package and its unused dependencies
```bash
sudo pacman -Rs packagename
```
`-Rns` also deletes its config backups (`.pacsave` files).

## Update everything
```bash
sudo pacman -Syu
```
Never run `pacman -Sy packagename` (sync without upgrading). It installs a package built for newer libraries than you have, which can break things. Always update everything with `-Syu`.

## Check for updates without installing
```bash
checkupdates
```
From `pacman-contrib`. Safe to run any time, no sudo.

## Search for a package
```bash
pacman -Ss keyword
```

## Check if a package is installed
```bash
pacman -Q packagename
```

## List all installed packages
```bash
pacman -Q
```

## List packages you installed yourself
```bash
pacman -Qe
```
Leaves out everything that was pulled in as a dependency. Handy for remembering what's on the system.

## Info about a package
```bash
pacman -Qi packagename   # installed: version, size, what needs it
pacman -Si packagename   # from the repos
```

## Which files a package installed
```bash
pacman -Ql packagename
```

## Which package owns a file
```bash
pacman -Qo /usr/bin/ls
```

## Which package provides a file you don't have
```bash
sudo pacman -Fy            # download the file lists (once, then now and again)
pacman -F commandname
```
Useful when a command is "not found" and you don't know what to install.

## Orphans (unused dependencies)
List them:
```bash
pacman -Qdt
```
Remove them all:
```bash
sudo pacman -Rns $(pacman -Qdtq)
```
Read the list before removing. If it says "no targets specified", there are none.

## Clear package cache
Pacman keeps every downloaded package in `/var/cache/pacman/pkg`. It can grow to many GB.

Keep the last 3 versions of each package (safest):
```bash
sudo paccache -r
```
Keep only the last version:
```bash
sudo paccache -rk1
```
Remove all cached versions of packages that aren't installed anymore:
```bash
sudo paccache -ruk0
```
`paccache` is in `pacman-contrib`. `sudo pacman -Sc` also works but keeps only installed versions, which means nothing to downgrade to.

## Downgrade a package
If an update broke something, install the old version from the cache:
```bash
ls /var/cache/pacman/pkg | grep packagename
sudo pacman -U /var/cache/pacman/pkg/packagename-1.2.3-1-x86_64.pkg.tar.zst
```
Pacman will upgrade it again at the next `-Syu`. To hold it, add it to `IgnorePkg` in `/etc/pacman.conf`:
```
IgnorePkg = packagename
```
Remove it from there once the bug is fixed.

## See what changed recently
```bash
grep -i upgraded /var/log/pacman.log | tail -30
```
Every install, removal and upgrade is logged here with a date. The first place to look when something broke after an update.

## Fixing common errors
### "unable to lock database"
Another pacman is running, or one crashed. If you're sure nothing else is running:
```bash
sudo rm /var/lib/pacman/db.lck
```

### "invalid or corrupted package (PGP signature)" / keyring errors
Usually the keyring is out of date. Update it first, then everything else:
```bash
sudo pacman -Sy archlinux-keyring
sudo pacman -Su
```

### "conflicting files" / "exists in filesystem"
A file is already there that pacman didn't install. Check who owns it with `pacman -Qo /path/to/file`. If nothing does, it's usually safe to delete it and retry.

### `.pacnew` files
When a package updates a config file you've edited, pacman saves the new one as `file.pacnew` instead of overwriting yours. Find them:
```bash
pacdiff -o
```
Compare and merge them by hand. `pacdiff` (without `-o`) walks you through it.

## AUR (paru)
For packages not in the official repos, use [[paru]] instead of `pacman`:
```bash
paru -S packagename
```
