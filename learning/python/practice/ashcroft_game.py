import time 

#slow input function 
def slow(text, speed=0.05):
    for character in text:
        print(character, end="", flush=True)
        time.sleep(speed)
    print()

slow(
"""
The engine hums as you drive down a dark road, the car stuggles driving throught the mud.
you see the light of the moon shining over the peek as you aproach a batterd sign, the 
rain is heavy as you scowel to try and read it. the sky crackels, lighting elumiates the 
sign, it reads Ashcroft Asylum.

the car sweak and comes to a stop
"""
)




choice = input("your phone rings, what do you do?"
               "\nAnswer your phone: A"
               "\nIgnore it: B\n"
               "> ")

for chars in choice:
    print(chars, end="", flush=True)
    time.sleep(0.05)
print()


if choice == "a":
    print(
"""
It is your sister Amy. 
""")

else:
    print(
"""
you open the door and step out the car.
""")



