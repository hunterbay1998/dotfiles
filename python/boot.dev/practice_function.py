# """
# def greet_hero(name):
#     return f"welcome, {name}!"
#
# message = greet_hero("frodo")
# print(message)
#
#
# def evil_guy(name):
#     return f"die, {name}"
#
# message = evil_guy("Sauron")
# print(message)
#
#
#
#
# def great_wizard(name):
#     return f"it can not be, {name}?"
#
# message = great_wizard("gandalf")
# print(message)
#
# """

# def small_hobbits(name1, name2):
#     greeting = f"hello, {name1.title()} and {name2.title()}"
#     count = 2
#     hobbit1 = "4ft 5in"
#     hobbit2 = "4ft 4in"
#     height = hobbit1, hobbit2
#     return greeting, count, height
#
# message, total, height = small_hobbits("pipin", "mary")
# print(message)
# print("number of hobbits:", total)
# print("height", height)

#
# def main_char(name):
#     return name.title()
#
# message = main_char("bailey")
# print(message)
#
# for messages in (1, 11):
#     print()
#
#
# def add(a, b):
#     return a + b
#
# def subtract(a, b):
#     return a - b
#
# choice = input("Select an operator +, -, *, / ")
#
# if choice == "+"
#
#
#
#
# c = int(input("what is your first number?"))
# d =int(input("what is your second number?"))
#
# print(add(c, d))
#
#

def greet(name):
    return f"hello {name}, nice to meet you!"


def respond_to_mood(mood):
    if mood == "good":
        return "glad to hear it!"
    elif mood == "bad":
        return "sorry to hear that, hope it gets better."
    else:
        return "fair enough."


def respond_to_age(age):
    if age < 18:
        return "you're young, plenty of time to learn Python!"
    else:
        return "never too late to learn Python!"


name = input("what's your name? ")
print(greet(name))

mood = input("how are you feeling? (good/bad) ")
print(respond_to_mood(mood))

age = int(input("how old are you? "))
print(respond_to_age(age))

print(f"bye {name}!")
