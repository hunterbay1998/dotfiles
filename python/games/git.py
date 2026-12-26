import subprocess

def run(cmd):
    result = subprocess.run(cmd, text=True, check=True)
    return result


GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def menu():
    print("1: git status")
    print("2: git pull")
    print("3: git add .")
    print("4: git commit -m")
    print("5: git push")
    print("q: quit")

menu()

def git_status():
    run(["git", "status"])

def git_pull():
    run(["git", "pull"])
    print(f"{GREEN}git pulled{RESET}")

def git_add():
    run(["git", "add", "."])
    print(f"{GREEN}git added{RESET}")

def git_commit():
    message = input("What is your comment\n> ")
    run(["git", "commit", "-m", message])

def git_push():
    run(["git", "push"])
    print(f"{GREEN}Pushed to github{RESET}")



while True:
    choice = input("> ")

    try:
        if choice == "1":
            git_status()

        elif choice == "2":
            git_pull()

        elif choice == "3":
            git_add()
        
        elif choice == "4":
            git_commit()

        elif choice == "5":
            git_push()
            break

        elif choice == "q":
            break

        else:
            print(f"{RED}Invalid options{RESET}")

    except subprocess.CalledProcessError:
        print(f"{RED}Git command failed{RESET}")



