# Python lists and dicts

Both store lots of values in one variable. A **list** keeps things in order. A **dict** gives each thing a label, so you can look it up by name.

## Start here

```python
games = ["Skyrim", "Doom", "Portal"]
ages = {"bailey": 28, "paula": 49}

print(games[0])          # Skyrim
print(ages["bailey"])    # 28
```

1. `games` is a list, made with square brackets `[]`
2. `ages` is a dict, made with curly brackets `{}`
3. `games[0]` gets the first item by its position
4. `ages["bailey"]` gets a value by its label, called a **key**

**Which one?** Use a list for a bunch of similar things. Use a dict when you want to look something up.

## Lists

### Get items

**Counting starts at 0**, not 1:

```python
games = ["Skyrim", "Doom", "Portal"]

games[0]           # Skyrim
games[1]           # Doom
games[-1]          # Portal, the last one
games[0:2]         # ['Skyrim', 'Doom'], stops before 2
len(games)         # 3
"Doom" in games    # True
```

### Change a list

```python
games = ["Skyrim", "Doom", "Portal"]

games.append("Tetris")    # add to the end
games.remove("Doom")      # remove by value
last = games.pop()        # remove the last one, and keep it
games[0] = "Oblivion"     # replace the first one

print(games)              # ['Oblivion', 'Portal']
print(last)               # Tetris
```

### Sort a list

```python
numbers = [3, 1, 2]

sorted(numbers)    # [1, 2, 3], a new list
numbers.sort()     # sorts the list itself, gives back None
```

- Don't write `numbers = numbers.sort()`, you'd lose the list and get `None`

## Dicts

A dict stores pairs: a key and its value.

### Get values

```python
ages = {"bailey": 28, "paula": 49}

ages["paula"]          # 49
ages.get("jason")      # None, not in there
ages.get("jason", 0)   # 0, your own default
"paula" in ages        # True, checks the keys
len(ages)              # 2
```

- `ages["jason"]` is an error if the key is missing. `.get()` isn't

### Change a dict

```python
ages = {"bailey": 28, "paula": 49}

ages["jason"] = 43    # new key: adds it
ages["paula"] = 50    # key already there: replaces the value
del ages["bailey"]    # removes the pair

print(ages)           # {'paula': 50, 'jason': 43}
```

- Each key can only be in there once

### Loop over a dict

```python
os_errors = {"linux": 2, "windows": 10, "mac_os": 5}

for os_name, count in os_errors.items():
    print(os_name, count)
```

| Use | Gives you |
|-----|-----------|
| `.items()` | Each key and value together |
| `.keys()` | Just the keys |
| `.values()` | Just the values |

To see them all at once, wrap it in `list()`:

```python
list(os_errors.keys())      # ['linux', 'windows', 'mac_os']
list(os_errors.values())    # [2, 10, 5]
list(os_errors.items())     # [('linux', 2), ('windows', 10), ('mac_os', 5)]
```

## A dict inside a dict

Good for storing several facts about each thing:

```python
users = {
    "bailey": {"age": 28, "editor": "neovim"},
    "paula": {"age": 49, "editor": "nano"},
}

users["bailey"]           # {'age': 28, 'editor': 'neovim'}
users["bailey"]["age"]    # 28
```

Read it left to right: get `bailey`, then get their `age`.

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `IndexError: list index out of range` | No item at that position | Counting starts at 0, so 3 items are 0, 1 and 2 |
| `KeyError: 'jason'` | That key isn't in the dict | Check the spelling, or use `.get()` |
| `ValueError: list.remove(x): x not in list` | It isn't in the list | Check with `in` first |
| The list turned into `None` | `x = x.sort()` or `x = x.append()` | Drop the `x =` |
| Two items joined into one | Missing comma: `["a" "b"]` is `["ab"]` | Put a comma between every item |

## Full example: package counter

```python
packages = ["neovim", "firefox", "neovim", "git", "firefox", "neovim"]
counts = {}

for package in packages:
    counts[package] = counts.get(package, 0) + 1    # 0 the first time we see it

for package, count in counts.items():
    print(package, count)
```

Prints:

```
neovim 3
firefox 2
git 1
```

## Cheat sheet

| I want | List | Dict |
|--------|------|------|
| Make an empty one | `[]` | `{}` |
| Get something | `x[0]` | `x["key"]` |
| Get it without an error | | `x.get("key")` |
| Add | `x.append(item)` | `x["key"] = value` |
| Remove | `x.remove(item)` | `del x["key"]` |
| How many? | `len(x)` | `len(x)` |
| Is it in there? | `item in x` | `"key" in x` |
| Loop | `for item in x:` | `for key, value in x.items():` |
