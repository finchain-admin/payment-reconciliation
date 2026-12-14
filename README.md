# payment-reconciliation

A tiny, dependency-free tool that matches your ledger against a payment provider's settlement file and lists every difference.

```
python reconcile.py ledger.csv settlement.csv
```

Both files have the columns `reference,amount,currency`. The exit code is `1` when there are breaks, so you can use it in a scheduled job.

It reports:

- payments you recorded that the provider did not settle
- provider rows you never recorded
- amount and currency differences
- duplicated references, which are never silently matched

Amounts use `Decimal`, never floating point.

## Tests

```
python -m unittest -v
```

## Production notes

Real reconciliation also needs fees, FX, refunds, chargebacks and a queue of unresolved breaks with owners.

## Background

[Payment reconciliation: how to match your ledger with settlement files](https://finchain-solutions.com/en/insights/payment-reconciliation-ledger-settlement/) · [Reconciliation glossary entry](https://finchain-solutions.com/en/glossary/reconciliation/)

Built by [FinChain Solutions](https://finchain-solutions.com/en/). MIT licence. Example code: review it against your own requirements before you use it with real money.
