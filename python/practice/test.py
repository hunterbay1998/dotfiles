import time 

intro = (
"""
The engine hums as you drive down a dark road, the car stuggles driving throught the mud.
you see the light of the moon shining over the peek as you aproach a batterd sign, the 
rain is heavy as you scowel to try and read it. the sky crackels, lighting elumiates the 
sign, it reads Ashcroft Asylum.
"""
)

#makes intro slow
for chars in intro:
    print(chars, end="", flush=True)
    time.sleep(0.08)
print()

print("The cars sqeaks as it comes to a stop.")

choice = input("your phone rings, what do you do?")

if choice == 


