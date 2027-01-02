import subprocess

def run(cmd):
    result = subprocess.run(cmd, text=True, check=True)
    return result


print("running samba mount")
print("would you like to make a dir")

def mkdir():
    run(["sudo", "sudo mkdir", "-p", f"{location}"])
    location = input("(location) >")



# will make a dir with sudo
def sudo():
    print("e.g (/mnt/folder) ")
    print("you picked sudo")
    location = input("> ")
    run(["sudo", "mkdir", "-vp", f"{location}",])


# will make a dir without sudo
def none_sudo():
    print("e.g (/mnt/folder) ")
    print("you picked none sudo")
    location = input("> ")
    run(["mkdir", "-vp", f"{location}",])


# main menu for options
def menu():
    options = [
        "1: sudo",
        "2: none sudo"
    ]
    for x in options:
        print(x)


# main condition for sudo/none_sudo options
    
def main():
    try:
        while True:
            menu()
            choice = input("> ")
            if choice == "1":
                sudo()
                break

            elif choice == "2":
                none_sudo()
                break

            else:
                print("Invalid choice")
                break

    except KeyboardInterrupt:
        print("\nCancelled")


while True:
    choice = input("> ")
    if choice == "y":
        main()
        





