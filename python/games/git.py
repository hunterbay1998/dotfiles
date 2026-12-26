import subprocess

def run(cmd):
    result = subprocess.run(cmd, text=True, check=True)
    return result


def menu():
    print("1: git status")
    print("2: git add .")
    print("3: git commit -m")
    print("4: git push")
    print("q: quit")

menu()

def git_status():
    run(["git", "status"])

def git_add():
    run(["git", "add", "."])
    print("git added")

def git_commit():
    message = input("What is your comment\n> ")
    run(["git", "commit", "-m", message])

def git_push():
    run(["git", "push"])
    print("Pushing to github")



while True:
    choice = input("> ")

    try:
        if choice == "1":
            git_status()

        elif choice == "2":
            git_add()

        elif choice == "3":
            git_commit()

        elif choice == "4":
            git_push()
            break

        elif choice == "q":
            break

        else:
            print("Invalid options")

    except subprocess.CalledProcessError:
        print("Git command failed")



