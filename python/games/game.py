#into
print("game intro with chars name")

print("your phone rings, its your sister Amy")


def phone_rings():
    print("what do you do?")
    print("1: answer it")
    print("2: ignore it")

phone_rings()

def phone_answer():
    print("converstion between amy and you")

def phone_ignore():
    print("ignoring the phone call")


while True:
    choice = input("> ")

    if choice == "1":
        phone_answer()
        break
    
    elif choice == "2":
        phone_ignore()
        break

    elif choice == "q":
        break
    
    else:
        print("please choice from the options")


print("you get out of the car and see the asylem")
print("there are big gates that are locked")
print("you look around and see the intercon")
print("you see a small gap in the bush that you could crawl though")


def intercom():
    print("1: check intercon")
    print("2: leave it alone")
    print("3: crawl though the gap")
intercom()

def check_intercom():
    print("you aprove the intercon and here a cracling noise")
    print("you here your name")
    for i in range(5):
        print("Ethan")
    print("Ethan: What the hell was that?")
    print("Ethan: I think I should look at the gap")
    print("1: leave intercon")
    print("2: press more buttons on the intercon")


def ignore_intercom():
    print("you ignore the intercon")
    print("1: walk towards the gap")
    print("2: check the intercom")

while True:
    choice = input("> ")

    if choice == "1":
        check_intercom()
        break
    elif choice == "2":
        ignore_intercom()
        break



