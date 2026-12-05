#!/usr/bin/env python3
"""Set up this Arch machine from setup.json: packages, services, system files, dotfiles.

Everything to install lives in setup.json next to this file. This script just
works through it step by step. Every step is safe to re-run: things already done
are skipped.

Usage:
    ./install.py                 run every step (asks once before starting)
    ./install.py --dry-run       show what would run, change nothing
    ./install.py --only packages,aur
    ./install.py --skip flatpak
    ./install.py --list          list the steps
    ./install.py --diff          compare setup.json with what's installed now

On a brand-new install without Python, run ./install.sh instead: it installs
Python, then runs this.
"""
import argparse
import filecmp
import getpass
import grp
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent      # dotfiles/install
DOTFILES = HERE.parent                      # dotfiles
SETUP = json.loads((HERE / "setup.json").read_text())

DRY_RUN = False
YES = False

BLUE, GREEN, YELLOW, RED, BOLD, RESET = (
    "\033[34m", "\033[32m", "\033[33m", "\033[31m", "\033[1m", "\033[0m")


# ---------- small helpers ----------

def header(text):
    print(f"\n{BLUE}==>{RESET} {BOLD}{text}{RESET}")


def info(text):
    print(f"    {text}")


def warn(text):
    print(f"    {YELLOW}! {text}{RESET}")


def run(cmd, check=True):
    """Run a command (a list), showing it first. In --dry-run only show it."""
    print(f"    {GREEN}${RESET} {' '.join(cmd)}")
    if DRY_RUN:
        return True
    result = subprocess.run(cmd)
    if result.returncode != 0:
        if check:
            sys.exit(f"{RED}Failed: {' '.join(cmd)}{RESET}")
        return False
    return True


def output(cmd):
    """Run a command quietly and return its output lines ([] if it fails)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        return []
    return r.stdout.split() if r.returncode == 0 else []


def ask(question, default=True):
    """Yes/no question. --yes answers the default."""
    if YES:
        return default
    hint = "[Y/n]" if default else "[y/N]"
    answer = input(f"    {question} {hint} ").strip().lower()
    return default if not answer else answer.startswith("y")


def have(command):
    return shutil.which(command) is not None


# ---------- what's on this machine ----------

def cpu_vendor():
    text = Path("/proc/cpuinfo").read_text()
    if "AuthenticAMD" in text:
        return "amd"
    if "GenuineIntel" in text:
        return "intel"
    return ""


def gpu_vendors():
    """Vendors of PCI display devices: {'amd', 'nvidia', 'intel'}."""
    names = {"0x1002": "amd", "0x10de": "nvidia", "0x8086": "intel"}
    found = set()
    for dev in Path("/sys/bus/pci/devices").iterdir():
        if (dev / "class").read_text().startswith("0x03"):  # 0x03xxxx = display
            found.add(names.get((dev / "vendor").read_text().strip(), "other"))
    return found


def pacman_repos():
    """Repo names enabled in /etc/pacman.conf, e.g. ['core', 'extra', 'multilib']."""
    repos = []
    for line in Path("/etc/pacman.conf").read_text().splitlines():
        line = line.strip()
        if line.startswith("[") and line != "[options]":
            repos.append(line.strip("[]"))
    return repos


def group_wanted(name, group):
    """Should this pacman group be installed here? Uses the group's "when"."""
    when = group.get("when")
    if when is None:
        return True
    if when == "amd-cpu":
        return cpu_vendor() == "amd"
    if when == "intel-cpu":
        return cpu_vendor() == "intel"
    if when == "amd-gpu":
        return "amd" in gpu_vendors()
    if when == "nvidia-gpu":
        if "nvidia" in gpu_vendors():
            return True
        return ask("No NVIDIA GPU found (it may be switched off). Install NVIDIA drivers anyway?",
                   default=False)
    if when == "cachyos-repo":
        if "cachyos" in pacman_repos():
            return True
        warn("CachyOS repo isn't set up, skipping: " + ", ".join(group["packages"]))
        warn("To add it, see https://wiki.cachyos.org/features/optimized_repos/ then re-run.")
        return False
    warn(f"Unknown 'when' in group {name}: {when}, skipping")
    return False


# ---------- steps ----------

def step_multilib():
    """Enable the multilib repo (32-bit packages, needed for Steam)."""
    if "multilib" in pacman_repos():
        info("multilib is already enabled")
        return
    run(["sudo", "sed", "-i", r"/^#\[multilib\]/,/^#Include/{s/^#//}", "/etc/pacman.conf"])
    run(["sudo", "pacman", "-Sy"])


def step_packages():
    """Install the pacman groups from setup.json (and update the system)."""
    wanted = []
    for name, group in SETUP["pacman"].items():
        if group_wanted(name, group):
            info(f"{name}: {group['about']} ({len(group['packages'])})")
            wanted += group["packages"]

    # pacman refuses the whole install if one name is unknown, so check first
    available = set(output(["pacman", "-Slq"]))
    missing = [p for p in wanted if p not in available]
    if missing:
        warn("Not found in your repos, skipping: " + ", ".join(missing))
    wanted = [p for p in wanted if p in available]
    run(["sudo", "pacman", "-Syu", "--needed", "--noconfirm", *wanted])


def step_aur_helper():
    """Install paru (from a repo if one has it, otherwise built from the AUR)."""
    helper = SETUP["aur_helper"]
    if have(helper):
        info(f"{helper} is already installed")
        return
    if helper in output(["pacman", "-Slq"]):
        run(["sudo", "pacman", "-S", "--needed", "--noconfirm", helper])
        return
    build = Path(tempfile.mkdtemp(prefix=f"{helper}-"))
    run(["git", "clone", f"https://aur.archlinux.org/{helper}.git", str(build)])
    print(f"    {GREEN}${RESET} cd {build} && makepkg -si --noconfirm")
    if not DRY_RUN:
        subprocess.run(["makepkg", "-si", "--noconfirm"], cwd=build, check=True)
    shutil.rmtree(build, ignore_errors=True)


def step_aur():
    """Install AUR packages with paru."""
    packages = list(SETUP["aur"])
    if not packages:
        return
    helper = SETUP["aur_helper"]
    if not have(helper) and not DRY_RUN:
        warn(f"{helper} isn't installed, run the aur-helper step first")
        return
    run([helper, "-S", "--needed", "--noconfirm", *packages])


def step_flatpak():
    """Add Flathub and install the Flatpak apps."""
    apps = list(SETUP["flatpak"])
    if not apps:
        return
    if not have("flatpak") and not DRY_RUN:
        run(["sudo", "pacman", "-S", "--needed", "--noconfirm", "flatpak"])
    run(["flatpak", "remote-add", "--if-not-exists", "flathub",
         "https://dl.flathub.org/repo/flathub.flatpakrepo"])
    installed = set(output(["flatpak", "list", "--app", "--columns=application"]))
    todo = [a for a in apps if a not in installed]
    if not todo:
        info("all Flatpak apps are installed")
        return
    run(["flatpak", "install", "-y", "--noninteractive", "flathub", *todo])


def step_system_files():
    """Copy files from install/system/ into / (asks before replacing a different file)."""
    for rel, about in SETUP["system_files"].items():
        src, dest = HERE / "system" / rel, Path("/") / rel
        if dest.exists() and filecmp.cmp(src, dest, shallow=False):
            info(f"/{rel} is up to date")
            continue
        if dest.exists():
            info(f"/{rel} differs from the repo copy ({about}):")
            subprocess.run(["diff", "-u", str(dest), str(src)])
            if not ask(f"Replace /{rel}?", default=False):
                continue
        run(["sudo", "install", "-Dm644", str(src), str(dest)])


def step_services():
    """Enable system services (they start on next boot)."""
    for unit, about in SETUP["services"].items():
        enabled = subprocess.run(["systemctl", "is-enabled", unit],
                                 capture_output=True, text=True).stdout.strip()
        if enabled == "enabled":
            info(f"{unit} is already enabled")
            continue
        info(f"{unit}: {about}")
        run(["sudo", "systemctl", "enable", unit], check=False)
    # the ufw service only loads rules; the firewall itself is switched on once
    if "ufw.service" in SETUP["services"] and have("ufw"):
        run(["sudo", "ufw", "enable"], check=False)


def step_groups():
    """Add you to the user groups in setup.json."""
    user = getpass.getuser()
    for group, about in SETUP["user_groups"].items():
        try:
            members = grp.getgrnam(group).gr_mem
        except KeyError:
            warn(f"group {group} doesn't exist yet (its package isn't installed?)")
            continue
        if user in members or os.getgid() == grp.getgrnam(group).gr_gid:
            info(f"already in {group}")
            continue
        info(f"{group}: {about}")
        run(["sudo", "usermod", "-aG", group, user])


def step_snapper():
    """Create snapper configs for the btrfs subvolumes in setup.json."""
    if not have("snapper") and not DRY_RUN:
        warn("snapper isn't installed")
        return
    existing = output(["snapper", "--no-headers", "--csvout", "list-configs",
                       "--columns", "config"])
    for config, path in SETUP["snapper"].items():
        if config in existing:
            info(f"snapper config {config} already exists")
            continue
        # fails if the folder isn't btrfs or .snapshots already exists; carry on
        if not run(["sudo", "snapper", "-c", config, "create-config", path], check=False):
            warn(f"couldn't create snapper config {config} for {path}")


def step_shell():
    """Make zsh your login shell."""
    shell = SETUP["shell"]
    current = os.environ.get("SHELL", "")
    if os.path.realpath(current) == os.path.realpath(shell):
        info(f"{shell} is already your shell")
        return
    run(["chsh", "-s", shell])


def step_dotfiles():
    """Link the dotfiles into $HOME with stow."""
    if not have("stow"):
        if DRY_RUN:
            print(f"    {GREEN}${RESET} cd {DOTFILES} && stow .")
        else:
            warn("stow isn't installed")
        return
    # check first: stow won't replace real files, and says which ones are in the way
    check = subprocess.run(["stow", "-n", "-v", "."], cwd=DOTFILES,
                           capture_output=True, text=True)
    if check.returncode != 0:
        warn("stow found files in the way. Move these, then re-run --only dotfiles:")
        for line in check.stderr.splitlines():
            if "existing target" in line or "over existing" in line:
                info(line.strip())
        return
    print(f"    {GREEN}${RESET} cd {DOTFILES} && stow .")
    if not DRY_RUN:
        subprocess.run(["stow", "."], cwd=DOTFILES, check=True)


# Steps run in this order. The name is what --only / --skip use.
STEPS = {
    "multilib": step_multilib,
    "packages": step_packages,
    "aur-helper": step_aur_helper,
    "aur": step_aur,
    "flatpak": step_flatpak,
    "system-files": step_system_files,
    "services": step_services,
    "groups": step_groups,
    "snapper": step_snapper,
    "shell": step_shell,
    "dotfiles": step_dotfiles,
}


# ---------- --diff ----------

def diff():
    """Show what's installed but missing from setup.json, and the other way round."""
    listed = {SETUP["aur_helper"], *SETUP["aur"]}
    for group in SETUP["pacman"].values():
        listed |= set(group["packages"])
    installed = set(output(["pacman", "-Qqe"]))  # explicitly installed

    extra = sorted(installed - listed)
    header("Installed, but not in setup.json")
    info(", ".join(extra) if extra else "nothing")

    # only flag packages this machine would actually install
    wanted = {SETUP["aur_helper"], *SETUP["aur"]}
    for name, group in SETUP["pacman"].items():
        when = group.get("when")
        if (when is None or (when == "amd-cpu" and cpu_vendor() == "amd")
                or (when == "intel-cpu" and cpu_vendor() == "intel")
                or (when == "amd-gpu" and "amd" in gpu_vendors())
                or (when == "cachyos-repo" and "cachyos" in pacman_repos())):
            wanted |= set(group["packages"])
    missing = sorted(wanted - installed)
    header("In setup.json, but not installed (or only installed as a dependency)")
    info(", ".join(missing) if missing else "nothing")

    apps = set(output(["flatpak", "list", "--app", "--columns=application"]))
    header("Flatpak")
    info("installed, not listed: " + (", ".join(sorted(apps - set(SETUP["flatpak"]))) or "nothing"))
    info("listed, not installed: " + (", ".join(sorted(set(SETUP["flatpak"]) - apps)) or "nothing"))


# ---------- main ----------

def main():
    global DRY_RUN, YES
    parser = argparse.ArgumentParser(description="Set up this machine from setup.json.")
    parser.add_argument("--dry-run", action="store_true", help="show commands, change nothing")
    parser.add_argument("--yes", "-y", action="store_true", help="don't ask, use the defaults")
    parser.add_argument("--only", help="comma-separated steps to run")
    parser.add_argument("--skip", help="comma-separated steps to leave out")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    parser.add_argument("--diff", action="store_true",
                        help="compare setup.json with what's installed and exit")
    args = parser.parse_args()
    DRY_RUN, YES = args.dry_run, args.yes

    if args.list:
        for name, fn in STEPS.items():
            print(f"  {name:<14} {fn.__doc__.splitlines()[0]}")
        return
    if args.diff:
        return diff()
    if os.geteuid() == 0:
        sys.exit("Run this as your normal user, not root (it uses sudo when needed).")

    names = list(STEPS)
    for option in (args.only, args.skip):
        for name in (option or "").split(","):
            if name and name not in STEPS:
                sys.exit(f"Unknown step '{name}'. Steps: {', '.join(STEPS)}")
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    if args.skip:
        names = [n for n in names if n not in args.skip.split(",")]

    print(f"{BOLD}Steps:{RESET} {', '.join(names)}" + ("  (dry run)" if DRY_RUN else ""))
    if not DRY_RUN and not ask("Start?"):
        return
    for name in names:
        header(f"{name}: {STEPS[name].__doc__.splitlines()[0]}")
        STEPS[name]()
    header("Done." + ("" if DRY_RUN else " Log out and back in (or reboot) for groups, shell and services."))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
