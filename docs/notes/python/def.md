# Python: writing your own functions

`def` lets you give a piece of code a name, so you can use it again without copying it. For the ones built into Python, see `functions.md`.

## Start here

```python
def greet(name):
    print(f"Hello {name}")


greet("Bailey")    # Hello Bailey
greet("Paula")     # Hello Paula
```

1. `def` means "define", make a new function
2. `greet` is the name you picked
3. `name` is a **parameter**, a variable that gets filled in when you use the function
4. The indented code is what it does
5. `greet("Bailey")` runs it. This is called **calling** the function

Nothing happens until you call it. The `def` part only teaches Python what `greet` means.

## 1. Give it information

```python
def describe(name, power):
    print(f"{name} has a power of {power}")


describe("Frodo", 5)                # filled in by order
describe(power=9000, name="Gandalf")    # filled in by name
```

### Default values

Used when you leave that one out:

```python
def roll(sides=6):
    print(f"Rolling a {sides} sided dice")


roll()      # Rolling a 6 sided dice
roll(20)    # Rolling a 20 sided dice
```

- Ones with a default go last: `def roll(name, sides=6)`

## 2. Get an answer back: return

```python
def add(a, b):
    return a + b


total = add(2, 3)
print(total)    # 5
```

- `return` hands the answer back, so you can store it
- `return` also ends the function. Nothing after it runs

### return or print?

`print` shows it to **you**. `return` gives it to your **code**.

```python
def add_print(a, b):
    print(a + b)


def add_return(a, b):
    return a + b


x = add_print(2, 3)     # shows 5 on the screen
y = add_return(2, 3)    # shows nothing

print(x)    # None, nothing was handed back
print(y)    # 5
```

If you want to use the answer later, use `return`.

### Return more than one thing

```python
def become_warrior(name, power):
    return f"{name} the warrior", power + 1


title, new_power = become_warrior("Bilbo", 10)
print(title)        # Bilbo the warrior
print(new_power)    # 11
```

## 3. Variables stay inside

A variable made in a function only exists in that function:

```python
def make_secret():
    secret = "ring"
    return secret


result = make_secret()
print(result)    # ring
```

`print(secret)` outside the function is a `NameError`. To get something out, `return` it.

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| Nothing happens | You never called it | Add `greet("Bailey")` under it, not indented |
| You get `None` | It prints but doesn't `return` | Add `return` |
| `missing 1 required positional argument: 'name'` | You left one out | Put it in the brackets, or give it a default |
| `takes 1 positional argument but 2 were given` | You gave it too many | Check the `def` line |
| `NameError` on a function | You called it above the `def` | Move the call below it |
| `NameError` on a variable | It was made inside the function | `return` it |

## Full example: ask yes or no

You can use this in lots of scripts:

```python
def ask_yes_no(question):
    while True:
        answer = input(f"{question} (yes/no) ").strip().lower()

        if answer == "yes":
            return True
        if answer == "no":
            return False

        print("Please type yes or no")


if ask_yes_no("Update now?"):
    print("Let's update")
else:
    print("Okay, no update")
```

`return` leaves the function, so it stops the loop too. No `break` needed.

## Cheat sheet

| I want | Use |
|--------|-----|
| Make a function | `def greet():` |
| Give it information | `def greet(name):` |
| Give it a default | `def roll(sides=6):` |
| Run it | `greet("Bailey")` |
| Hand back an answer | `return answer` |
| Hand back two | `return a, b` |
| Store the answer | `x = add(2, 3)` |
| Leave early | `return` |
