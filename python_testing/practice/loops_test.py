options = ["bluetooth", "settings, sound", "brightness"]

choice = input("Do you wanna see option\nyes(y) no(n)")



while True:
    for option in options:
        if choice == "y":
            print(option) 
        elif choice == "no":
            break
        
                


