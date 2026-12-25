---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Andrea Cimi - 10 videos]]"]
---
## Rules as taught
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | S&P 500 futures and other markets; 5-minute, with 1-minute to confirm (also daily for swings) | [The Only Trading STRATEGY you'll EVER need](https://www.youtube.com/watch?v=e_RlG84pq6g); [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Session hours | Examples are New York cash session | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Data needed (bars, trades, order book) | Volume profile (value area = 70% of volume); footprint and delta to confirm | [The Only Trading STRATEGY you'll EVER need](https://www.youtube.com/watch?v=e_RlG84pq6g); [How to ACTUALLY use Volume Profiles](https://www.youtube.com/watch?v=qihraSSdI_M) |
| Entry condition, as a yes/no test | Price leaves a range, then a candle closes back inside; enter on the test toward the other side. Extra confirmation: volume strong out, weak on the way further, strong again on the way back | [The Only Trading STRATEGY you'll EVER need](https://www.youtube.com/watch?v=e_RlG84pq6g) |
| Stop | Beyond the failed excursion; the range example only says stop below for a long | [How to ACTUALLY use Volume Profiles](https://www.youtube.com/watch?v=qihraSSdI_M) |
| Target and exits | Other side of the value area, or the point of control if conservative | [How to ACTUALLY use Volume Profiles](https://www.youtube.com/watch?v=qihraSSdI_M) |
| Position size and daily loss limit | NOT STATED |  |
| When not to trade | Against the trend it has a lower win rate (still allowed) | [The Only Trading STRATEGY you'll EVER need](https://www.youtube.com/watch?v=e_RlG84pq6g) |

## Vague terms to define
- "Range": how many bars and how it is drawn
- "Strong" and "weak" volume

## Suggestions (not from the video): 1-minute stock version
Claude's simplification for a long-only test on US stocks. Every number here is a starting guess, fixed before testing, not something the trader said. A result on this version says nothing about the original order flow method.

- **Range:** previous regular session's value area
- **Entry:** today opens inside it; a 5-minute close below the value area low; within 60 minutes a 5-minute close back above; then a dip to the value area low that closes above it; buy next open
- **Stop:** lowest price of the excursion
- **Target:** previous point of control; exit 15:55


### Choices made when coding it
- The dip to the value area low is checked on 1-minute bars and has no time limit
- If price stays below for more than 60 minutes, no trade that day
- Days that open more than 15% from the previous close are skipped

Shared settings: [[Stock test settings]].
