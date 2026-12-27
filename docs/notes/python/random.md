# Python random

random lets Python pick things by chance: roll dice, flip coins, shuffle a list.

```python
import random
```

Don't name your script `random.py`, it breaks the import.

## Start here

This flips a coin:

```python
import random

coin = random.choice(["heads", "tails"])
print(coin)
```

1. `["heads", "tails"]` is the list to pick from
2. `random.choice()` picks one of them
3. `coin` stores what it picked

Run it a few times and the answer changes. Yours won't always match the examples below.

## 1. A random number

```python
random.randint(1, 6)     # a whole number from 1 to 6, like a dice
random.uniform(1, 6)     # a decimal, like 3.7281...
random.random()          # a decimal from 0 up to 1
```

- `randint` **includes both ends**, so you can get 1 and 6. That's different to `range(1, 6)`, which stops at 5

## 2. Pick from a list

```python
games = ["Skyrim", "Doom", "Portal", "Tetris"]

random.choice(games)          # one of them
random.sample(games, k=2)     # two different ones, as a list
random.choices(games, k=2)    # two, but could be the same one twice
```

- `choice` gives you one, `choices` gives you a list
- `sample` never picks the same item twice

### Make some more likely

```python
random.choices(["common", "rare"], weights=[90, 10], k=1)[0]
```

- `common` comes up about 90 times in 100
- `[0]` gets the item out of the list

## 3. Shuffle a list

```python
cards = ["ace", "king", "queen"]

random.shuffle(cards)
print(cards)
```

- It changes the list itself and gives back `None`, so don't write `cards = random.shuffle(cards)`

## 4. Do something by chance

```python
if random.random() < 0.25:
    print("critical hit!")    # about 1 time in 4
```

## 5. Get the same results every time: seed

Useful when you're testing:

```python
random.seed(5)
first = random.randint(1, 100)

random.seed(5)
second = random.randint(1, 100)

print(first == second)    # True
```

- Same seed, same "random" numbers

> **Careful:** don't use `random` for passwords, it can be predicted. Use `secrets`, which also comes with Python: `secrets.token_urlsafe(16)`

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `module 'random' has no attribute 'choice'` | Your script is called `random.py` | Rename it |
| The number never changes | You picked it once, outside the loop | Move `randint()` inside the loop |
| The list turned into `None` | `x = random.shuffle(x)` | Drop the `x =` |
| `Cannot choose from an empty sequence` | The list is empty | Check with `if games:` first |
| `Sample larger than population` | You asked `sample` for more than the list has | Lower `k`, or use `choices` |
| You get `['Doom']`, not `Doom` | `choices` gives a list | Use `choice`, or add `[0]` |

## Full example: dice game

```python
import random

player = random.randint(1, 6)
computer = random.randint(1, 6)

print(f"You rolled {player}")
print(f"Computer rolled {computer}")

if player > computer:
    print("You win!")
elif player < computer:
    print("You lose")
else:
    print("It's a draw")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| A whole number | `random.randint(1, 6)` |
| A decimal number | `random.uniform(1, 6)` |
| One thing from a list | `random.choice(items)` |
| A few different things | `random.sample(items, k=3)` |
| A few, repeats allowed | `random.choices(items, k=3)` |
| Mix up a list | `random.shuffle(items)` |
| A 25% chance | `if random.random() < 0.25:` |
| Same results each run | `random.seed(5)` |
