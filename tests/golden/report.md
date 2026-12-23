# prompt-diff report: 20260101-093000-abcd

- **Test set:** `tests.yaml`
- **A:** `a.txt on fake:x`
- **B:** `b.txt on fake:y`
- **Date:** 2026-01-01 09:30:00

## Summary

| Variant | Pass rate | Wins | Losses | Ties |
| --- | --- | --- | --- | --- |
| A | 2/3 (67%) | 1 | 1 | 1 |
| B | 2/3 (67%) | 1 | 1 | 1 |

Unscored cases: 1 of 4.

## Cases

### same

**A** (pass)

```
Paris
```

**B** (pass)

```
Paris
```

### regression

**A** (pass)

```
It landed in 1969.
```

**B** (fail)

```
It landed on the Moon in the late nineteen sixties, during the Nixon administration.
```

### added-and-removed-lines

**A** (unscored)

```
intro
only in A
shared
last
```

**B** (unscored)

```
intro
shared
last
only in B
```

### code-block

**A** (fail)

```
Use x: 1
```

**B** (pass)

````
```py
x = 1
```
````
