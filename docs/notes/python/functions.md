# Python functions

A function is a named piece of code that does a job. These ones are built into Python, so there's nothing to import.

## Start here

```python
name = input("What is your name? ")
print("Hello " + name)
print(len(name))
```

If you type `Bailey`, it prints:

```
Hello Bailey
6
```

1. `input()` asks a question and waits for you to type an answer
2. `name` stores what you typed
3. `print()` shows text on the screen
4. `len()` counts the characters

## 1. Using a function

Write its name, then brackets. What you put inside the brackets is called an **argument**:

```python
len("hello")    # "hello" is the argument
```

- An argument can be any value: a string, int, float or variable
- Some functions take more than one, with commas between them: `round(3.14159, 2)`
- The brackets are what run it. `len` without them does nothing

Many functions **return** a value, which means they hand you back an answer. Store it in a variable to use it later:

```python
length = len("hello")
print(length)    # 5
```

## 2. Show something: print()

```python
age = 28

print("hello")           # hello
print(age)               # 28
print("I am", age)       # I am 28
print(f"I am {age}")     # I am 28
```

- Quotes mean that exact text. No quotes means a variable
- Commas add a space between each part, and work with numbers
- The `f` before the quotes lets you put variables inside `{}`

## 3. Ask for something: input()

```python
name = input("What is your name? ")
```

- Shows the text, then waits for you to type and press Enter
- Leave a space before the last quote, or your typing sits right against the question
- **It always gives you a string**, even if you type a number. See `int()` below

## 4. Count something: len()

```python
len("hello")              # 5
len("hello you")          # 9, spaces count too
len(["cat", "dog"])       # 2, items in a list
```

- Doesn't work on numbers. `len(28)` is an error, `len(str(28))` gives `2`

## 5. Change the type: str(), int(), float()

| Function | Turns it into | Example | Gives |
|----------|---------------|---------|-------|
| `str()` | Text | `str(28)` | `"28"` |
| `int()` | A whole number | `int("28")` | `28` |
| `float()` | A decimal number | `float("3.5")` | `3.5` |

### str(): joining text and numbers

`+` can't join a string and a number, so turn the number into a string first:

```python
print("I am " + str(28) + " years old.")    # I am 28 years old.
```

### int(): doing maths with input()

```python
age = int(input("How old are you? "))
print(age + 1)
```

- Without `int()`, `age + 1` is an error because `age` is a string
- `int("hello")` is an error, it has to look like a whole number
- `int(3.9)` gives `3`. It cuts off the decimal, it doesn't round

## 6. Round a number: round()

```python
round(3.7)           # 4
round(3.2)           # 3
round(3.14159, 2)    # 3.14
```

- The second argument is how many decimal places to keep
- Handy for the long numbers `/` gives you:

```python
23 / 7              # 3.2857142857142856
round(23 / 7, 2)    # 3.29
```

- Without a second argument you get an int, with one a float stays a float

> **Careful:** a number exactly halfway goes to the nearest **even** number, not always up. This is called banker's rounding, and it stops errors building up over many sums.

```python
round(0.5)    # 0
round(1.5)    # 2
round(2.5)    # 2, not 3
round(3.5)    # 4
```

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `can only concatenate str (not "int") to str` | `+` between text and a number | `str()` around the number, or use an f-string |
| `invalid literal for int()` | The text isn't a whole number | Check what was typed. Use `float()` for `"3.5"` |
| `object of type 'int' has no len()` | `len()` on a number | `len(str(28))` |
| `NameError: name 'hello' is not defined` | Missing quotes, or a typo in a variable name | `print("hello")` |
| Prints `<built-in function len>` | Missing brackets | `len("hello")` |

An error message looks like this. **Read the last line first**, it says what went wrong. The lines above it show where:

```
Traceback (most recent call last):
  File "test.py", line 1, in <module>
    print("I am " + 28 + " years old.")
          ~~~~~~~~^~~~
TypeError: can only concatenate str (not "int") to str
```

## Full example: age next year

```python
name = input("What is your name? ")
age = int(input("How old are you? "))    # text to number, so we can add 1

next_age = age + 1

print("Hello " + name)
print("Next year you will be " + str(next_age))    # number back to text
print(f"Your name has {len(name)} letters")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Show something | `print("hello")` |
| Put a variable in text | `print(f"I am {age}")` |
| Ask for text | `input("Name? ")` |
| Ask for a whole number | `int(input("Age? "))` |
| Count characters or items | `len(x)` |
| Turn into text | `str(x)` |
| Turn into a whole number | `int(x)` |
| Turn into a decimal number | `float(x)` |
| Round to a whole number | `round(x)` |
| Round to 2 decimal places | `round(x, 2)` |
