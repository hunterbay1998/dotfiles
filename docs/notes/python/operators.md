# Python operators

Operators are the symbols that do maths, compare things and join things, like `+` and `==`.

## Start here

```python
price = 10
amount = 3

total = price * amount
print(total)         # 30
print(total > 20)    # True
```

1. `*` multiplies
2. `>` asks a question, and the answer is `True` or `False`

Some words you'll see:

- **Value:** one piece of data, like `5`, `3.5` or `"hello"`
- **Operator:** the symbol, like `*`
- **Expression:** values and operators together that give an answer, like `5 * 5`

## 1. Maths

| Symbol | Does | Example | Gives |
|--------|------|---------|-------|
| `+` | Add | `2 + 2` | `4` |
| `-` | Subtract | `5 - 1` | `4` |
| `*` | Multiply | `2 * 6` | `12` |
| `/` | Divide | `23 / 7` | `3.2857142857142856` |
| `//` | Divide, whole times only | `23 // 7` | `3` |
| `%` | What's left over | `23 % 7` | `2` |
| `**` | Power | `3 ** 2` | `9` |

### / or // or %

Think of sharing 23 sweets between 7 people:

```python
23 / 7     # 3.2857142857142856, the exact answer
23 // 7    # 3, they get 3 each
23 % 7     # 2, there are 2 left over
```

- `/` always gives a float, even when it divides evenly: `4 / 2` is `2.0`

### What % is good for

Nothing left over means it divides evenly:

```python
10 % 2         # 0
10 % 2 == 0    # True, so 10 is even
```

### ** power

Multiplies a number by itself. 3² in school maths is `3 ** 2`:

```python
3 ** 2    # 9, 3 x 3
2 ** 8    # 256, 2 x 2 x 2 x 2 x 2 x 2 x 2 x 2
5 ** 0    # 1, anything to the power of 0 is 1
```

## 2. With text

```python
"hello " + "world"    # 'hello world'
"ab" * 3              # 'ababab'
```

- `+` can't join text and a number. Use an f-string, or `str()`

## 3. Change a variable

```python
score = 10

score += 5    # same as score = score + 5
score -= 3    # same as score = score - 3
score *= 2    # same as score = score * 2

print(score)    # 24
```

## 4. Compare things

```python
5 == 5          # True, equal
5 != 5          # False, not equal
5 > 3           # True, more than
5 <= 3          # False, less than or equal
"a" in "cat"    # True, is it in there?
```

- One `=` stores a value. Two `==` asks if they're the same

## 5. Combine questions

```python
True and False    # False, both have to be true
True or False     # True, only one has to be
not True          # False, flips it
```

More on these in `conditionals.md`.

## 6. What runs first

Same as school maths: brackets, then powers, then multiply and divide, then add and subtract.

```python
2 + 3 * 6      # 20, 3 * 6 goes first
(2 + 3) * 6    # 30, the brackets go first
```

With brackets inside brackets, start from the inside:

```python
(5 - 1) * ((7 + 1) / (3 - 1))    # 16.0
# 4 * (8 / 2)
# 4 * 4.0
# 16.0, a float because of the /
```

**Not sure? Add brackets.** They cost nothing and make it easier to read. You don't need to memorise this table:

| Order | Operator | What it does |
|-------|----------|--------------|
| 1 | `()` | Brackets |
| 2 | `**` | Power |
| 3 | `-x` | Makes a number negative |
| 4 | `*` `/` `//` `%` | Multiply and divide |
| 5 | `+` `-` | Add and subtract |
| 6 | `==` `!=` `<` `<=` `>` `>=` `in` `is` | Compare |
| 7 | `not` | Flips it |
| 8 | `and` | Both |
| 9 | `or` | Either |

- Maths on the same row runs left to right. `**` is the exception, it runs right to left

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `2.0` when you wanted `2` | `/` always gives a float | Use `//` |
| `ZeroDivisionError` | Dividing by 0 | Check it isn't 0 first |
| `"5" * 2` gives `55` | It's text, so it repeats | `int("5") * 2` |
| `-2 ** 2` gives `-4` | The power goes first | `(-2) ** 2` |
| `2 ** 3 ** 2` gives `512` | Powers run right to left | `(2 ** 3) ** 2` gives `64` |
| `0.1 + 0.2` gives `0.30000000000000004` | Computers can't store some decimals exactly | `round(0.1 + 0.2, 2)` |

## Full example: minutes to hours

```python
total = 135

hours = total // 60      # how many whole hours fit
minutes = total % 60     # what's left over

print(f"{hours}h {minutes}m")    # 2h 15m
```

## Cheat sheet

| I want | Use |
|--------|-----|
| The exact answer | `a / b` |
| How many whole times | `a // b` |
| What's left over | `a % b` |
| Is it even? | `x % 2 == 0` |
| A power | `a ** b` |
| Add to a variable | `x += 1` |
| Same / not the same | `a == b` / `a != b` |
| Is it in there? | `a in b` |
| Make something run first | `( )` |
