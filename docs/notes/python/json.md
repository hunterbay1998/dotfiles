# Python json

JSON is a way to save data as text. Your script forgets everything when it ends, so save it to a JSON file and load it next time.

```python
import json
```

Don't name your script `json.py`, it breaks the import.

## Start here

```python
import json
from pathlib import Path

file = Path("scores.json")
scores = {"bailey": 10, "paula": 15}

file.write_text(json.dumps(scores, indent=4))    # save
loaded = json.loads(file.read_text())            # load

print(loaded["paula"])    # 15
```

1. `json.dumps()` turns the dict into text
2. `file.write_text()` saves that text to a file
3. `file.read_text()` reads it back
4. `json.loads()` turns it into a dict again

`scores.json` now looks like this:

```json
{
    "bailey": 10,
    "paula": 15
}
```

`Path("scores.json")` has no folder, so it goes in the folder you ran the script from.

> **Careful:** `write_text()` replaces everything in the file.

## 1. dumps and loads

The `s` stands for **string**:

```python
json.dumps({"a": 1})      # '{"a": 1}', dict to text
json.loads('{"a": 1}')    # {'a': 1}, text to dict
```

- `indent=4` spreads it over lines so it's easy to read
- You'll also see `json.dump()` and `json.load()`, without the `s`. Those work with a file you've opened with `open()`

## 2. What you can save

| Python | JSON |
|--------|------|
| dict | `{}` |
| list | `[]` |
| `"text"` | `"text"` |
| `5`, `3.5` | `5`, `3.5` |
| `True` / `False` | `true` / `false` |
| `None` | `null` |

- A `Path` or a date won't save. Turn it into text first with `str()`
- Dict keys turn into text: `{1: "a"}` comes back as `{"1": "a"}`

## 3. Change something in the file

Load it, change it, save it:

```python
scores = json.loads(file.read_text())
scores["jason"] = 7
file.write_text(json.dumps(scores, indent=4))
```

Changing `scores` doesn't change the file until you save it.

## 4. When the file isn't there yet

The first time you run a script, there's nothing to load:

```python
if file.exists():
    scores = json.loads(file.read_text())
else:
    scores = {}
```

## 5. Writing JSON by hand

It's stricter than Python:

- Double quotes only: `"name"`, not `'name'`
- No comma after the last item
- No comments
- `true`, `false` and `null`, not `True`, `False` and `None`

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `JSONDecodeError: Expecting value: line 1 column 1` | The file is empty, or isn't JSON | Look inside it. Put `{}` in it to start again |
| Any other `JSONDecodeError` | A mistake in the file | It tells you the line. Look for quotes and commas |
| `Object of type PosixPath is not JSON serializable` | It can't save a `Path` | `str(path)` |
| `FileNotFoundError` | The file isn't there, or you ran it from another folder | Check `file.exists()`, or use a full path |
| Your changes didn't save | You only changed the dict | `write_text()` it again |
| `KeyError: 1` after loading | Keys turned into text | `scores["1"]` |

## Full example: count your visits

Run it a few times and the number goes up:

```python
import json
from pathlib import Path

file = Path("visits.json")

if file.exists():
    visits = json.loads(file.read_text())
else:
    visits = {}

name = input("Name? ").strip().lower()
visits[name] = visits.get(name, 0) + 1

file.write_text(json.dumps(visits, indent=4))
print(f"{name} has been here {visits[name]} times")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Dict to text | `json.dumps(data)` |
| Easy to read text | `json.dumps(data, indent=4)` |
| Text to dict | `json.loads(text)` |
| Save to a file | `file.write_text(json.dumps(data, indent=4))` |
| Load from a file | `json.loads(file.read_text())` |
