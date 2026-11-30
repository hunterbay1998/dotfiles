#!/usr/bin/env python3
"""Snapshots: see what changed, create and delete (snapper).

Asks for your sudo password once when it opens (snapper needs root even to
list snapshots). The preview shows which files a snapshot changed: for a
pre/post pair (like the ones update.py makes) that's what the update did; for
a single snapshot it's what changed since then.

Keys:  Enter  = full list of changed files (in less)
       Ctrl-D = delete (both halves of a pre/post pair)
       Ctrl-T = switch config (root / home)
"""
import json
import shutil
import subprocess
import sys

import ui

PREVIEW_FILES = 60


def snapper(cfg, *args, interactive=False):
    cmd = ["sudo", "-n", "snapper", "-c", cfg, *args]
    if interactive:
        return ui.run_interruptible(cmd[:1] + cmd[2:]).returncode == 0  # allow a password prompt
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def configs():
    r = subprocess.run(["snapper", "list-configs"], capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines()[2:]:  # skip the header and the ─── rule
        name = line.split("│")[0].split("|")[0].strip()
        if name:
            out.append(name)
    return out


def snapshots(cfg):
    raw = snapper(cfg, "--jsonout", "list")
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    snaps = data.get(cfg, []) if isinstance(data, dict) else data
    return [s for s in snaps if s.get("number", 0) != 0]  # 0 is "now", not a snapshot


def pair_range(s, snaps):
    """(from, to) for snapper status: a pre/post pair, or snapshot..now."""
    n = s["number"]
    if s.get("type") == "post" and s.get("pre-number"):
        return s["pre-number"], n
    if s.get("type") == "pre":
        post = next((x["number"] for x in snaps if x.get("pre-number") == n), None)
        return (n, post) if post else (n, 0)
    return n, 0


# ---------- preview ----------

def preview(cfg, num):
    snaps = snapshots(cfg) or []
    s = next((x for x in snaps if str(x["number"]) == num), None)
    if not s:
        print("Couldn't read snapshots (sudo timed out? reopen the menu)")
        return
    a, b = pair_range(s, snaps)
    what = f"#{a} → #{b}" if b else f"#{a} → now"
    print(f"#{s['number']}  {s.get('type', '')}  {s.get('date', '')}\n{s.get('description') or ''}\n")
    print(f"Changes {what}   (+ added  - deleted  c changed)\n")
    out = snapper(cfg, "status", f"{a}..{b}")
    if out is None:
        print("Couldn't compare (sudo timed out?)")
        return
    lines = out.splitlines()
    print("\n".join(lines[:PREVIEW_FILES]) or "No changes")
    if len(lines) > PREVIEW_FILES:
        print(f"\n… and {len(lines) - PREVIEW_FILES} more (Enter for the full list)")


# ---------- main ----------

def main():
    for tool in ("fzf", "snapper", "sudo"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    cfgs = configs()
    if not cfgs:
        sys.exit("No snapper configs found (see `snapper create-config`).")
    print("snapper needs root to read snapshots.")
    if ui.run_interruptible(["sudo", "-v"]).returncode != 0:
        sys.exit("sudo failed")

    cfg = "root" if "root" in cfgs else cfgs[0]
    status = ""
    while True:
        snaps = snapshots(cfg)
        if snaps is None:
            ui.run_interruptible(["sudo", "-v"])  # timestamp ran out: ask again
            snaps = snapshots(cfg) or []
        by_num = {str(s["number"]): s for s in snaps}
        items = ["__create\t  Create a snapshot now…"]
        for s in sorted(snaps, key=lambda s: -s["number"]):
            kind = {"pre": "pre ", "post": "post", "single": "    "}.get(s.get("type"), "    ")
            pair = f"(after #{s['pre-number']})" if s.get("type") == "post" and s.get("pre-number") else ""
            items.append(f"{s['number']}\t#{s['number']:<5} {s.get('date', '')[:16]:<16} {kind} "
                         f"{(s.get('description') or '')[:40]:<40} {pair:<12} {s.get('cleanup') or ''}")
        header = (f"{cfg}: {len(snaps)} snapshots\n"
                  "Enter: changed files · Ctrl-D: delete · Ctrl-T: switch config")
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, f"Snapshots ({cfg})", keyed=True, header=header,
                             expect="ctrl-d,ctrl-t",
                             preview=f"{sys.executable} {__file__} --preview {cfg} {{1}}",
                             preview_window="right,55%,wrap")
        if choice is None:
            return
        status = ""
        if key == "ctrl-t":
            cfg = cfgs[(cfgs.index(cfg) + 1) % len(cfgs)]
        elif choice == "__create":
            try:
                desc = input("Description for the snapshot: ").strip() or "manual"
            except EOFError:
                continue
            ok = snapper(cfg, "create", "-d", desc, "--cleanup-algorithm", "number", interactive=True)
            status = f"Created a snapshot: {desc}" if ok else "Couldn't create the snapshot"
        elif choice in by_num:
            s = by_num[choice]
            a, b = pair_range(s, snaps)
            if key == "ctrl-d":
                nums = [str(n) for n in {a, b} if n] if s.get("type") in ("pre", "post") else [choice]
                if ui.confirm(f"Delete snapshot {' and '.join('#' + n for n in nums)}?",
                              "Yes, delete (can't be undone)"):
                    ok = snapper(cfg, "delete", *nums, interactive=True)
                    status = f"Deleted #{', #'.join(nums)}" if ok else "Couldn't delete"
            else:
                out = snapper(cfg, "status", f"{a}..{b}") or "Couldn't compare\n"
                ui.run_interruptible(["less", "-R"], input=out or "No changes\n", text=True)


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Create a snapshot']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2], sys.argv[3])
        else:
            main()
    except KeyboardInterrupt:
        print()
