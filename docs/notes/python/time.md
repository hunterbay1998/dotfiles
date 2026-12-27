# Python time

time lets your script wait, and measure how long things take. For dates and clock times, there's `datetime`, further down.

```python
import time
```

Don't name a script `datetime.py`, it breaks the `datetime` import.

## Start here

```python
import time

print("Loading...")
time.sleep(2)
print("Done")
```

1. It prints `Loading...`
2. `time.sleep(2)` waits for 2 seconds
3. Then it prints `Done`

## 1. Wait: sleep

```python
time.sleep(1)      # 1 second
time.sleep(0.5)    # half a second
```

- It's always in **seconds**. For 5 minutes, use `time.sleep(5 * 60)`
- Your whole script stops while it waits. `Ctrl-c` quits it

### Print on the same line while waiting

```python
for number in range(3):
    print(".", end="", flush=True)
    time.sleep(0.5)

print()
```

- `end=""` stops `print` going to a new line
- `flush=True` shows it straight away. Without it, the dots can all appear at the end

## 2. Time something: perf_counter

Works like a stopwatch. Look at it before and after, then take one from the other:

```python
start = time.perf_counter()

time.sleep(1)    # the thing you're timing

taken = time.perf_counter() - start
print(f"Took {taken:.2f} seconds")
```

- One number on its own means nothing. Only the difference matters

## 3. Dates and clock times: datetime

This comes with Python too:

```python
from datetime import datetime, timedelta

now = datetime.now()

print(now.year)    # like 2026
print(now.hour)    # 0 to 23
```

### Make it look nice: strftime

```python
now.strftime("%d/%m/%Y")    # like 27/12/2026
now.strftime("%H:%M")       # like 17:04
now.strftime("%A %d %B")    # like Sunday 27 December
```

| Code | Gives |
|------|-------|
| `%d` | Day, `27` |
| `%m` | Month, `12` |
| `%Y` | Year, `2026` |
| `%H` | Hour, `17` |
| `%M` | Minute, `04` |
| `%S` | Second, `09` |
| `%A` | Day name, `Sunday` |
| `%B` | Month name, `December` |

- Capitals matter: `%m` is month, `%M` is minute
- For filenames, `%Y-%m-%d` is best. Sorting by name then puts them in date order

### Add or take away time

```python
tomorrow = now + timedelta(days=1)
an_hour_ago = now - timedelta(hours=1)
```

### Days between two dates

```python
start = datetime(2026, 12, 1)
end = datetime(2026, 12, 25)

print((end - start).days)    # 24
```

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| It waits far too long | `sleep` is in seconds, not milliseconds | Half a second is `0.5`, not `500` |
| `module 'datetime' has no attribute 'now'` | You wrote `import datetime` | `from datetime import datetime` |
| The minutes show the month | `%m` instead of `%M` | `%H:%M` |
| The dots all appear at once | Python is saving them up | `flush=True` |
| `'str' object cannot be interpreted as an integer` from `sleep` | `input()` gave you text | `int(input("Seconds? "))` |

## Full example: countdown

```python
import time

seconds = int(input("Seconds: "))

for left in range(seconds, 0, -1):    # count down to 1
    print(left)
    time.sleep(1)

print("Time's up!")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Wait 2 seconds | `time.sleep(2)` |
| Start a stopwatch | `start = time.perf_counter()` |
| Read the stopwatch | `time.perf_counter() - start` |
| Now | `datetime.now()` |
| Today's date for a filename | `datetime.now().strftime("%Y-%m-%d")` |
| The time as text | `datetime.now().strftime("%H:%M")` |
| Tomorrow | `datetime.now() + timedelta(days=1)` |
| Days between dates | `(end - start).days` |
