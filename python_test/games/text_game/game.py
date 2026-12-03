print("Welcome to the game type quit to exit!")

rooms = {
    "hall": {
        "description": "A dusty hall. Doors lead north and east.",
        "exits": {"north": "library", "east": "kitchen"},
    },
    "library": {
        "description": "Shelves of old books. The hall is to the south.",
        "exits": {"south": "hall"},
    },
    "kitchen": {
        "description": "A cold kitchen. The hall is to the west.",
        "exits": {"west": "hall"},
    },
}

current_room = "hall"

playing = True

while playing:
    print(rooms[current_room]["description"])
    command = input("> ")
    words = command.split()

    if command == "quit":
        playing = False
    
    elif words[0] =="go":
        direction = words[1]
    
    if direction in rooms[current_room]["exits"]:
        print("you can go that way")
    else:
        print("You can't go that way.")
