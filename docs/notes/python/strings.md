# Python strings

A string is text. Anything inside quotes is a string, even `"28"`.

## Start here

```python
name = "  Bailey "
clean = name.strip().lower()

print(clean)                # bailey
print(f"Hello {clean}")     # Hello bailey
```

1. `.strip()` removes the spaces at both ends
2. `.lower()` makes it lowercase
3. You can put one after the other, they run left to right
4. The `f` lets you put a variable inside the text

**Strings never change.** These give you a new string, so you have to store it:

```python
name = "bailey"

name.upper()           # does nothing useful, the answer is thrown away
name = name.upper()    # now it's stored
print(name)            # BAILEY
```

## 1. Make a string

```python
one = "double quotes"
two = 'single quotes, works the same'
three = """for text
over several lines"""
```

- Got a `'` in the text? Use double quotes: `"don't"`
- `\n` is a new line: `"one\ntwo"`

## 2. Put variables in text: f-strings

```python
name = "Bailey"
price = 3.14159

print(f"Hello {name}")          # Hello Bailey
print(f"Next year: {28 + 1}")   # Next year: 29
print(f"{price:.2f}")           # 3.14, two decimal places
```

- Don't forget the `f`, or it prints the `{}` as they are

## 3. Clean it up

```python
"  hi  ".strip()                  # 'hi'
"Hello".lower()                   # 'hello'
"Hello".upper()                   # 'HELLO'
"bailey".capitalize()             # 'Bailey'
"my file.txt".replace(" ", "_")   # 'my_file.txt'
"notes.txt".removesuffix(".txt")  # 'notes'
```

- `.strip().lower()` is good for `input()`, so `" YES "` still matches `"yes"`

## 4. Check it

```python
"notes.txt".endswith(".txt")     # True
"notes.txt".startswith("no")     # True
"note" in "notes.txt"            # True
"28".isdigit()                   # True, only digits
len("notes")                     # 5
```

## 5. Split and join

`.split()` turns a string into a list. `.join()` turns a list into a string.

```python
"vim git firefox".split()          # ['vim', 'git', 'firefox']
"a:b:c".split(":")                 # ['a', 'b', 'c']
"one\ntwo".splitlines()            # ['one', 'two']
", ".join(["vim", "git"])          # 'vim, git'
```

- With empty brackets, `.split()` splits on any spaces or new lines
- `.join()` looks backwards: what goes **between** the items comes first

## 6. Get part of it

Works like a list, and counts from 0:

```python
word = "python"

word[0]      # 'p'
word[-1]     # 'n', the last one
word[0:3]    # 'pyt', stops before 3
word[3:]     # 'hon', from 3 to the end
```

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| The string didn't change | You didn't store the answer | `name = name.upper()` |
| It prints `{name}` | Missing the `f` | `f"Hello {name}"` |
| `can only concatenate str (not "int") to str` | `+` between text and a number | Use an f-string |
| `SyntaxError: unterminated string literal` | A quote is missing | Check both ends. Use `"don't"`, not `'don't'` |
| It should match but doesn't | Capitals or hidden spaces | `.strip().lower()`. `print(repr(x))` shows hidden ones |
| `sequence item 0: expected str instance, int found` | `.join()` on a list of numbers | `str()` each one first |

## Full example: tidy a filename

```python
name = input("Filename: ")

name = name.strip().lower().replace(" ", "_")

if not name.endswith(".txt"):
    name = name + ".txt"

print(f"Saved as {name}")
```

Type `  My Shopping List` and it prints `Saved as my_shopping_list.txt`.

## Cheat sheet

| I want | Use |
|--------|-----|
| Put a variable in text | `f"Hello {name}"` |
| Two decimal places | `f"{x:.2f}"` |
| Remove spaces at the ends | `s.strip()` |
| Lowercase / uppercase | `s.lower()` / `s.upper()` |
| Swap some text | `s.replace("old", "new")` |
| Check the start / end | `s.startswith("a")` / `s.endswith("z")` |
| Is this text in it? | `"a" in s` |
| Text to list | `s.split()` |
| List to text | `", ".join(items)` |
| How long? | `len(s)` |
