state = "heads"

while True:
    if state == "heads":
        print("you have a coin in your hand")
        choice = input("type 'tails' to filp the coin ")

        if choice == "tails":
            state = "tails"

    elif state == "tails":
        print("you are on tails")
        choice = input("type 'heads' to flip the coin ")

        if choice == "heads":
            state = "heads"
        elif choice == "exit":
            break
