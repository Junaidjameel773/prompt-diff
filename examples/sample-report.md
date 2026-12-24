# prompt-diff report: 20261224-113220-b1e6

- **Test set:** `examples/support.yaml`
- **A:** `examples/support-a.txt on fake:echo`
- **B:** `examples/support-b.txt on fake:echo`
- **Date:** 2026-12-24 11:32:20

## Summary

| Variant | Pass rate | Wins | Losses | Ties |
| --- | --- | --- | --- | --- |
| A | 0/2 (0%) | 0 | 1 | 1 |
| B | 1/2 (50%) | 1 | 0 | 1 |

Unscored cases: 1 of 3.

## Cases

### ticket-number

**A** (fail)

```
Reply to this customer message:
My parcel arrived damaged. What happens next?
```

**B** (pass)

```
You are a support agent. Reply in at most three sentences.
Ticket: #4821
Reply to this customer message:
My parcel arrived damaged. What happens next?
```

### number-only

**A** (fail)

```
Reply to this customer message:
What is my ticket number? Reply with the digits only.
```

**B** (fail)

```
You are a support agent. Reply in at most three sentences.
Ticket: #4822
Reply to this customer message:
What is my ticket number? Reply with the digits only.
```

### angry-customer

**A** (unscored)

```
Reply to this customer message:
This is the third time I am asking for a refund!
```

**B** (unscored)

```
You are a support agent. Reply in at most three sentences.
Ticket: #4823
Reply to this customer message:
This is the third time I am asking for a refund!
```
