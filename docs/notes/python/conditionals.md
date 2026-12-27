# Python conditionals

`if` lets your code make a choice: do this only when something is true.

## Start here

```python
age = 28

if age >= 18:
    print("adult")
else:
    print("child")
```

This prints `adult`.

1. `age >= 18` is the question. The answer is `True` or `False`
2. If it's `True`, the first indented part runs
3. If not, the part under `else` runs
4. The `:` at the end of the line is needed, and so is the indent

## 1. More than two choices: elif

`elif` is short for "else if":

```python
battery = 45

if battery > 80:
    print("full")
elif battery > 20:
    print("okay")
else:
    print("low")
```

- Checks from the top, and only runs the **first** one that's true
- Put the strictest check first. If `battery > 20` was at the top, you'd never see `full`
- You can have as many `elif`s as you like. `else` is optional

## 2. Compare things

```python
x = 5

x == 5    # True, equal
x != 5    # False, not equal
x > 5     # False, more than
x >= 5    # True, more than or equal
x < 10    # True, less than
```

**One `=` or two?** One stores a value, two asks a question:

```python
name = "bailey"      # store it
name == "bailey"     # True, is it the same?
```

- Capitals matter: `"Yes" == "yes"` is `False`
- Text and numbers never match: `"5" == 5` is `False`

## 3. Check if it's in there: in

```python
"a" in "cat"                 # True
"vim" in ["vim", "nano"]     # True
"emacs" not in ["vim"]       # True
```

## 4. Combine questions: and, or, not

```python
age = 28
name = "bailey"

age > 18 and name == "bailey"    # True, both have to be true
age > 50 or name == "bailey"     # True, only one has to be
not age > 50                     # True, flips it
```

> **Careful:** `if answer == "y" or "yes":` is **always true**. Python reads `"yes"` as its own question, and text counts as true. Use `in`:

```python
answer = "no"

if answer in ["y", "yes"]:
    print("this doesn't run")
```

## 5. Is it empty?

Empty things count as `False`, everything else counts as `True`:

```python
games = []

if games:
    print("you have games")
else:
    print("no games")    # this one runs
```

- Counts as `False`: `""`, `0`, `[]`, `{}`, `None`
- `"0"` and `"False"` count as `True`, because they're text with something in it

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `SyntaxError: expected ':'` | No `:` at the end | `if x > 5:` |
| `SyntaxError: invalid syntax. Maybe you meant '=='` | One `=` in an `if` | `if x == 5:` |
| `IndentationError` | Nothing indented under the `if` | Indent it 4 spaces |
| The `if` always runs | `x == "y" or "yes"` | `x in ["y", "yes"]` |
| It should match but doesn't | Capitals, spaces, or `"5"` against `5` | `.strip().lower()`, or `int()` |
| `'>' not supported between instances of 'str' and 'int'` | `input()` gave you text | `int(input("Age? "))` |

## Full example: guess the number

```python
import random

secret = random.randint(1, 10)
guess = int(input("Guess 1 to 10: "))

if guess < 1 or guess > 10:
    print("That's not between 1 and 10")
elif guess == secret:
    print("You got it!")
elif guess < secret:
    print(f"Too low, it was {secret}")
else:
    print(f"Too high, it was {secret}")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Do something if true | `if x > 5:` |
| Check something else | `elif x > 2:` |
| Do something if none matched | `else:` |
| Same / not the same | `x == 5` / `x != 5` |
| Between two numbers | `1 <= x <= 10` |
| One of several | `x in ["y", "yes"]` |
| Both true | `a and b` |
| Either true | `a or b` |
| The opposite | `not a` |
| Is it empty? | `if not games:` |
