## Arguments
- the data or value you pass inside a function's parentheses
- can be any value or data type, such as a string, int, float, or variable

## print()
- print text inside the strings.

## input()
- print text inside the string but also allow the use to input back.

## len()
- length, converts the number of characters inside a string and prints the integer. 

## str()
- you are covering a integer to a string 
```python 
print("I am " + str(28) + " years old." )
I am 28 years old.
```

- error example
- python can't use a int and a string together so this is where the str() function come in.
```python
I am 28 years old.
>>> print("I am " + 28 + " years old." )
Traceback (most recent call last):
  File "<python-input-7>", line 1, in <module>
    print("I am " + 28 + " years old." )
          ~~~~~~~~^~~~
TypeError: can only concatenate str (not "int") to str
>>> 
```


## round()
- rounds a float to the nearest whole number

```python
round(3.7)     # 4
round(3.2)     # 3
```

- exact .5 rounds to the nearest **even** number, not always up
- this is called banker's rounding, it stops errors building up over many sums

```python
round(0.5)     # 0
round(1.5)     # 2
round(2.5)     # 2   <- not 3
round(3.5)     # 4
```

- a second argument sets how many decimal places to keep

```python
round(3.14159, 2)    # 3.14
round(3.14159, 3)    # 3.142
```

- useful for tidying up the long floats that `/` gives you

```python
23 / 7              # 3.2857142857142856
round(23 / 7, 2)    # 3.29
```

- with no second argument it gives an int, with one it gives a float

```python
round(3.7)       # 4     -> int
round(3.7, 1)    # 3.7   -> float
```
