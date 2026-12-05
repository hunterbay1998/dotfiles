"""Shared helpers for the package and update scripts."""

import subprocess
import sys
import threading
import time

GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
RESET = "\033[0m"


def heading(text):
    print(f"\n{GREEN}{text}{RESET}")


def warn(text):
    print(f"\n{YELLOW}{text}{RESET}")


def run(cmd, check=True):
    """Run a command, showing its output. Returns the exit code."""
    result = subprocess.run(cmd)
    if check and result.returncode != 0:
        print(f"\n{RED}Command failed: {' '.join(cmd)}{RESET}")
        sys.exit(result.returncode)
    return result.returncode


def output(cmd):
    """Run a command and return its output lines (empty list on failure)."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout.split() if result.returncode == 0 else []


def has(program):
    return subprocess.run(["which", program], capture_output=True).returncode == 0


def sudo_keepalive():
    """Ask for the sudo password once and keep it fresh in the background."""
    if subprocess.run(["sudo", "-v"]).returncode != 0:
        sys.exit(1)

    def refresh():
        while True:
            time.sleep(60)
            subprocess.run(["sudo", "-n", "true"], capture_output=True)

    threading.Thread(target=refresh, daemon=True).start()


def ask(question, default=False):
    hint = "[Y/n]" if default else "[y/N]"
    answer = input(f"{question} {hint} ").strip().lower()
    return default if not answer else answer.startswith("y")


def show_done(code):
    if code == 0:
        print(f"\n{GREEN}● {RESET}Done! Press Enter to close...", end="")
    else:
        print(f"\n{RED}● {RESET}Failed (exit {code}). Press Enter to close...", end="")
    input()


def fzf_pick(items, preview, label, color="green", extra_args=()):
    """Show an fzf multi-select picker and return the chosen items."""
    cmd = [
        "fzf", "--multi",
        "--preview", preview,
        "--preview-label", label,
        "--preview-label-pos", "bottom",
        "--preview-window", "down:65%:wrap",
        "--bind", "alt-p:toggle-preview",
        "--bind", "alt-d:preview-half-page-down,alt-u:preview-half-page-up",
        "--bind", "alt-k:preview-up,alt-j:preview-down",
        "--color", f"pointer:{color},marker:{color}",
        *extra_args,
    ]
    result = subprocess.run(cmd, input="\n".join(items), stdout=subprocess.PIPE, text=True)
    return result.stdout.split()
