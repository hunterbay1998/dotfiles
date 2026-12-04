


directories = {
    "main": [
        "Documents",
        "Pictures",
        "Downloads",
        "Videos",
    ],
    "Documents": [
        "scripts",
        "games",
        "server",
    ],

}

cmds = ["cd", "ls", "pwd"]

while True:
    shell = input("> ")
    
    if shell == "ls":
        for folder in directories["main"]:
            print(folder)
    
    elif shell == "":
        print("working Directory")




