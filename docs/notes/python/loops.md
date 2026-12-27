# Python loops

A loop runs the same code more than once. `for` goes through a group of things. `while` keeps going until something changes.

## Start here

```python
games = ["Skyrim", "Doom", "Portal"]

for game in games:
    print(game)

print("done")
```

Prints:

```
Skyrim
Doom
Portal
done
```

1. `game` is a new variable. It holds one item at a time
2. The indented code runs once for each item
3. `print("done")` isn't indented, so it runs once, after the loop

**Which one?** Use `for` when you have a group of things or a set number of times. Use `while` when you don't know how many times it will take.

## 1. Loop a number of times: range()

```python
for number in range(3):
    print(number)    # 0, then 1, then 2
```

- Starts at 0 and **stops before** the number you give it

```python
list(range(3))           # [0, 1, 2]
list(range(1, 4))        # [1, 2, 3], start at 1
list(range(0, 10, 5))    # [0, 5], go up in 5s
```

## 2. Loop with a counter: enumerate()

```python
options = ["bluetooth", "sound", "brightness"]

for number, option in enumerate(options, start=1):
    print(number, option)
```

Prints:

```
1 bluetooth
2 sound
3 brightness
```

- Good for menus
- Without `start=1` it counts from 0

## 3. Loop until something changes: while

```python
lives = 3

while lives > 0:
    print("lives left:", lives)
    lives = lives - 1

print("game over")
```

- Checks `lives > 0` before each go, and stops when it's `False`
- Something inside has to change, or it never stops

> **Stuck in a loop?** Press `Ctrl-c` in the terminal to stop it.

## 4. Stop or skip: break and continue

- `break` leaves the loop completely
- `continue` skips to the next item

```python
for number in [1, 2, 3, 4, 5]:
    if number == 2:
        continue    # skip 2
    if number == 4:
        break       # stop here
    print(number)   # prints 1, then 3
```

- **In a loop inside a loop, `break` only leaves the inner one**

## 5. Keep asking until it's right

`while True` loops forever, and `break` gets you out:

```python
while True:
    answer = input("Update? (yes/no) ").strip().lower()

    if answer in ["yes", "no"]:
        break

    print("Please type yes or no")

print("You said", answer)
```

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| It never stops | Nothing changes the `while` check, or `break` is never reached | `Ctrl-c`, then check what changes inside the loop |
| It still doesn't stop after `break` | `break` only left the inner loop | Use one loop if you can, or put it in a function and `return` |
| Only happens once, at the end | The line isn't indented | Indent it to put it inside the loop |
| The last number is missing | `range()` stops before the end | `range(1, 11)` for 1 to 10 |
| `'int' object is not iterable` | `for x in 5` | `for x in range(5)` |
| Items get skipped | Removing from a list while looping over it | Loop over a copy: `for x in list(games):` |

## Full example: a menu

```python
options = ["bluetooth", "sound", "brightness"]

while True:
    for number, option in enumerate(options, start=1):
        print(number, option)

    choice = input("Pick a number, or q to quit: ")

    if choice == "q":
        print("bye")
        break
    elif choice in ["1", "2", "3"]:
        print("You picked", options[int(choice) - 1])    # the list counts from 0
    else:
        print("Not an option")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Go through a list | `for item in items:` |
| Go through a dict | `for key, value in d.items():` |
| Do it 5 times | `for i in range(5):` |
| Count 1 to 10 | `for i in range(1, 11):` |
| Number each item | `for i, item in enumerate(items, start=1):` |
| Loop until something changes | `while x > 0:` |
| Loop until I say stop | `while True:` with a `break` |
| Leave the loop | `break` |
| Skip to the next one | `continue` |
