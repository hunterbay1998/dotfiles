import subprocess

def main(cmd):
        result = subprocess.run(cmd, 
        capture_output=True,
        check=True,
        text=True,
        )
        return result

# pacman -Qm | wc -l
# checks for aur packages installed on the system and counts them
cmd = ["pacman", "-Qm"]
res = main(cmd)

count = len(res.stdout.splitlines())
print(f"AUR packages installed: {count}")

