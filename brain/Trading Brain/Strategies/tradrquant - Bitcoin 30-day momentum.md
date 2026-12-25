---
type: strategy
status: incomplete
sources: ["[[2026-12-25 tradrquant - Bitcoin time series momentum]]"]
---
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | Bitcoin; daily data, weekly rebalance | [00:21], [01:09] said |
| Session hours | Around the clock (crypto) | inferred |
| Data needed (bars, trades, order book) | Daily closing prices | inferred |
| Entry condition, as a yes/no test | Is the 30-day return above zero? Yes: long. No: flat, or short with perpetuals | [00:24] said, shown |
| Stop | NOT STATED (the signal flip is the only exit) |  |
| Target and exits | Exit when the signal flips | [01:10] said |
| Position size and daily loss limit | Size = target volatility / current volatility, for example 20% target. No daily loss limit | [00:44] said, shown |
| When not to trade | NOT STATED |  |

## Vague terms to define
- Window for "current volatility"
- Maximum size

## Suggestions (not from the video)
This is complete enough to test with two added choices: 30-day realized volatility and a 100% size cap. The current backtester cannot run it: it is intraday stocks only. Compare against simply holding Bitcoin.
