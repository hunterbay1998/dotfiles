# Paru

Paru is an AUR helper. The AUR (Arch User Repository) has packages that aren't in the official repos, made by users. Paru downloads, builds and installs them, and works like [[pacman]] for everything else.

## Install paru
```bash
sudo pacman -S --needed base-devel git
git clone https://aur.archlinux.org/paru.git
cd paru
makepkg -si
```
`paru-bin` builds faster (it's precompiled) if the normal one takes too long.

## Install a package
```bash
paru -S packagename
```
Paru shows you the PKGBUILD (the build script) first. AUR packages are made by users, not Arch, so skim it for anything odd before saying yes.

## Update everything (including AUR)
```bash
paru
```
Plain `paru` is the same as `paru -Syu`.

## Search for a package
```bash
paru -Ss keyword
```
Or `paru keyword` to search and pick from a numbered list.

## Remove a package
```bash
paru -R packagename
paru -Rs packagename   # and its unused dependencies
```

## List AUR packages you have installed
```bash
paru -Qm
```
`-Qm` = installed packages that aren't from the official repos.

## Clear build files
```bash
paru -Sc
```
Paru keeps downloaded sources in `~/.cache/paru`. This clears them along with pacman's cache.

## Yay
Yay is the other popular AUR helper. It does the same job, and the commands are the same (`yay -S`, `yay -Syu`, `yay -Ss`, `yay -Rs`). You only need one. To install yay instead, use the steps above with `yay.git` instead of `paru.git`.
