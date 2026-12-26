import subprocess

def run(cmd):
    result = subprocess.run(cmd, text=True, check=True)
    return result


GREEN = "\033[32m"
RED = "\033[31m"
BOLD = "\033[1m"
GREY = "\033[38;5;246m"
RESET = "\033[0m"


def menu():
    print(f"{BOLD}1{RESET}{GREY}: git status{RESET}")
    print(f"{BOLD}2{RESET}{GREY}: git add .{RESET}")
    print(f"{BOLD}3{RESET}{GREY}: git commit -m{RESET}")
    print(f"{BOLD}4{RESET}{GREY}: git push{RESET}")
    print(f"{BOLD}5{RESET}{GREY}: git pull{RESET}")
    print(f"{BOLD}q{RESET}{GREY}: quit{RESET}")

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
            git_add()

        elif choice == "3":
            git_commit()

        elif choice == "4":
            git_push()
            break

        elif choice == "5":
            git_pull()

        elif choice == "q":
            print(f"{GREEN}Quitting{RESET}")
            break

        else:
            print(f"{RED}Invalid options{RESET}")

    except subprocess.CalledProcessError:
        print(f"{RED}Git command failed{RESET}")



