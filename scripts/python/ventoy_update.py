import subprocess
import time


# run a command inside a folder
def run(cmd, folder):
    subprocess.run(
        cmd,
        check=True,
        cwd=folder,
        text=True,
    )


# print text slowly
def slow_text(text, speed=0.10):
    for character in text:
        print(character, end="", flush=True)
        time.sleep(speed)
    print()


try:
    print("loading script for ventoy")
    slow_text("|#######################|", speed=0.15)

    # show where ventoy is
    subprocess.run([
        "find",
        "/home/bailey/Downloads",
        "-name",
        "Ventoy2Disk.sh"
    ])

    slow_text("Version number")
    version = input("Path to ventoy folder: /home/bailey/Downloads/ventoy-")
    folder = "/home/bailey/Downloads/ventoy-" + version

    # show the disks
    subprocess.run(["lsblk"])

    device = input("Path to device (e.g. /dev/sda): ")

    run(["sudo", "sh", "Ventoy2Disk.sh", "-u", device], folder)
    slow_text("Ventoy update complete, have a nice day. :)")

except KeyboardInterrupt:
    print("\nCancelled.")