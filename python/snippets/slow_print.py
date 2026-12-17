import time

def slow(text, speed=0.10):
    for character in text:
        print(character, end="", flush=True)
        time.sleep(speed)
    print()

