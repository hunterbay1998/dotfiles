import subprocess
import os

def run(cmd, folder):
    result = subprocess.run(
        cmd,
        check=True,
        cwd=folder,
        text=True
    )
    return result


folder = os.path.expanduser("~/dotfiles")
try:
    answer = input("Do you want to see git status? (y/n): ")
    if answer == "y":
        run(["git", "status"], folder)
        input("Press Enter to continue, or Ctrl+C to cancel: ")

    print("(running git add .)\n")
    run(["git", "add", "."], folder)

    print("(running git commit)\n")
    message = input("Enter your commit message: ")
    run(["git", "commit", "-m", message], folder)

    print("(running git push)\n")
    run(["git", "push"], folder)

except KeyboardInterrupt:
    print("\nCancelled.")
except subprocess.CalledProcessError:
    print("A git command failed, read the message above.")
