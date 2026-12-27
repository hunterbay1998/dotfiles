# Python errors

An error means Python got stuck and stopped. It also tells you what went wrong and where. `try` and `except` let your script carry on instead of stopping.

## Start here

```python
try:
    age = int(input("How old are you? "))
    print("Next year you'll be", age + 1)
except ValueError:
    print("That's not a whole number")
```

1. Python tries the code under `try`
2. If you type `28`, it works, and `except` is skipped
3. If you type `hello`, `int()` fails with a `ValueError`
4. Python jumps to `except`, and the script doesn't crash

## 1. Read an error

```
Traceback (most recent call last):
  File "/home/user/test.py", line 3, in <module>
    age = int("hello")
ValueError: invalid literal for int() with base 10: 'hello'
```

Start at the bottom:

1. **Last line:** the type of error (`ValueError`), then what went wrong
2. **Line above:** the code that broke
3. **Above that:** the file and line number

If there are lots of `File` lines, look for the lowest one that's in **your** file.

## 2. Common errors

| Error | Usually means |
|-------|---------------|
| `SyntaxError` | A typo: missing `:`, quote or bracket. Check the line above too |
| `IndentationError` | The spaces at the start of a line are wrong |
| `NameError` | Python doesn't know that name. A typo, missing quotes, or missing import |
| `TypeError` | Wrong type, like `"a" + 1` |
| `ValueError` | Right type, bad value, like `int("hello")` |
| `IndexError` | No item at that position in the list |
| `KeyError` | That key isn't in the dict |
| `AttributeError` | That thing doesn't have that method, like `[1].upper()` |
| `FileNotFoundError` | The file or folder isn't there |
| `PermissionError` | You're not allowed to touch that file |
| `ModuleNotFoundError` | A typo in the import, or it isn't installed |

## 3. Catch an error

Always name the error you expect:

```python
ages = {"bailey": 28}

try:
    print(ages["jason"])
except KeyError:
    print("jason isn't in there")
```

> **Careful:** `except:` with no name catches everything, even your typos and `Ctrl-c`. It hides the real problem.

### See the message

```python
try:
    int("hello")
except ValueError as e:
    print("Problem:", e)
```

### Different errors

```python
def divide(a, b):
    try:
        return int(a) / int(b)
    except ValueError:
        return "not a number"
    except ZeroDivisionError:
        return "can't divide by zero"


divide("6", "2")    # 3.0
divide("6", "x")    # not a number
divide("6", "0")    # can't divide by zero
```

## 4. else and finally

```python
try:
    number = int("5")
except ValueError:
    print("failed")
else:
    print("worked")      # only if there was no error
finally:
    print("finished")    # always runs
```

You won't need these often.

## 5. Cause an error yourself: raise

Stops the script when something isn't right:

```python
def set_age(age):
    if age < 0:
        raise ValueError("age can't be negative")
    return age
```

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| It still crashes | You're catching a different error | Read the last line, and use that name |
| `except` runs and you don't know why | It's hiding the message | `except ValueError as e:` then `print(e)` |
| `NameError` after the `try` | It failed before the variable was made | Use the variable inside the `try`, or in `else` |
| `SyntaxError` isn't caught | Python checks the whole file before running it | Fix the typo |

## Full example: keep asking for a number

```python
while True:
    try:
        days = int(input("Days since you last shaved? "))
    except ValueError:
        print("Please type a whole number, like 1 or 2")
    else:
        break

print(f"{days} days")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Try something that might fail | `try:` |
| Handle an error | `except ValueError:` |
| See the message | `except ValueError as e:` |
| Catch two the same way | `except (ValueError, KeyError):` |
| Run only if it worked | `else:` |
| Always run | `finally:` |
| Cause an error | `raise ValueError("message")` |
