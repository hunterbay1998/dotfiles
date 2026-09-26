# Math Operators

## The operators

### `**` power
- multiplies a number by itself, as many times as the right number says
- left number is the base, right number is the exponent
- the same as the little raised number in school maths, 3² is `3 ** 2`

```python
2 ** 8     # 256   -> 2 x 2 x 2 x 2 x 2 x 2 x 2 x 2
3 ** 2     # 9     -> 3 x 3, "three squared"
5 ** 0     # 1     -> anything to the power of 0 is 1
```

### `*` multiply
- normal multiplication
- also repeats a string when used with an int

```python
2 * 6          # 12
"ab" * 3       # 'ababab'
```

### `/` divide
- normal division
- always gives a float back, even when it divides evenly

```python
23 / 7     # 3.2857142857142856
4 / 2      # 2.0   -> still a float
```

### `//` floor divide
- divides, then throws away everything after the decimal point
- tells you how many whole times a number fits

```python
23 // 7    # 3     -> 7 fits into 23 three times
4 // 2     # 2
```

### `%` modulo
- gives the remainder, what is left over after the division
- useful for "is this even" and "every Nth time" checks

```python
23 % 7     # 2     -> 23 - 21 = 2
10 % 2     # 0     -> no remainder, so 10 is even
```

### `+` add
- normal addition
- also joins two strings together

```python
2 + 2              # 4
"hello " + "world" # 'hello world'
```

### `-` subtract
- normal subtraction
- also works as a minus sign on a single value

```python
5 - 1      # 4
-3         # negative three
```

## / vs // vs %
- `/` gives the full answer as a float
- `//` gives how many whole times it fits
- `%` gives what's left over

```python
23 / 7     # 3.2857142857142856
23 // 7    # 3   -> 7 fits into 23 three times
23 % 7     # 2   -> 23 - 21 = 2
```

## Order of operations
- multiply and divide happen before add and subtract
- parentheses beat everything

```python
2 + 3 * 6      # 20  -> 3 * 6 first, then 2 + 18
(2 + 3) * 6    # 30  -> parens force the addition first
```

- innermost parens first, working outward

```python
(5 - 1) * ((7 + 1) / (3 - 1))   # 16.0
# (5 - 1) -> 4
# (7 + 1) -> 8, (3 - 1) -> 2
# 8 / 2   -> 4.0   (float, because /)
# 4 * 4.0 -> 16.0
```

- one float in the expression makes the whole answer a float

## Precedence, highest to lowest

| # | Operator | What it does |
|---|----------|--------------|
| 1 | `()` | groups part of an expression so it runs first |
| 2 | `**` | power |
| 3 | `-x` `+x` | makes a single value negative or positive |
| 4 | `*` `/` `//` `%` | multiply, divide, floor divide, remainder |
| 5 | `+` `-` | add, subtract |
| 6 | `<` `<=` `>` `>=` | compares two values, gives `True` or `False` |
| 6 | `==` `!=` | is equal to, is not equal to |
| 6 | `in` `not in` | is this value inside that list or string |
| 6 | `is` `is not` | are these the exact same object in memory |
| 7 | `not` | flips `True` to `False` and back |
| 8 | `and` | `True` only if both sides are true |
| 9 | `or` | `True` if either side is true |

- anything on the same level runs left to right

```python
5 > 3          # True
5 == 5         # True
5 != 5         # False
"a" in "cat"   # True
not True       # False
True and False # False
True or False  # True
```

## Gotchas
- `**` beats unary minus on the left

```python
-2 ** 2    # -4, because it means -(2 ** 2)
2 ** -1    # 0.5, this is fine
```

- `**` is the only one that runs right to left

```python
2 ** 3 ** 2    # 512, because it's 2 ** (3 ** 2)
```

- whitespace between operators is ignored

```python
2    +        2    # 4
```

- ints have no size limit, they never overflow

```python
48565878 * 578453    # 28093077826734
```

## Tip
- you don't have to memorise the table
- extra parentheses cost nothing and make the intent obvious

```python
2 + (3 * 6)    # redundant, but clear
```
