state = "off"

while True:
    if state == "off":
        print("the room is dark")
        choice = input("type 'on' to flip the light on ")
        
        if choice == "on":
            state = "on"

    elif state == "on":
        print("the light is bright")
        choice = input("type 'off' to turn it off")

        if choice == "off":
            state = "off"
        elif choice == "exit":
            break

