import json 
import subprocess

#use run() for function
def run(cmd):
    result = subprocess.run(
        cmd,
        check=True,
        text=True
        )  
    return result

def lists(install):
    with open(install, "r", encoding="utf-8") as f:
        result = json.load(f)
    return result

packages = lists("packages.json")

cmd = run(["sudo", "pacman", "-S", "--needed",])

try:
    if cmd == 