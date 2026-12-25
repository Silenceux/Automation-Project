---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Andrea Cimi - 10 videos]]"]
---
## Rules as taught
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | S&P 500 futures; 5-minute to frame, 1-minute to confirm | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Session hours | New York session | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Data needed (bars, trades, order book) | 10-day composite and previous session volume profile; big-trade prints, footprint, cumulative delta | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Entry condition, as a yes/no test | Session opens inside the previous value area; at its edge one side puts in heavy volume with no progress (delta one way, price the other), then a strong reversal; enter as the 5-minute candle closes | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Stop | Beyond the edge ('likely somewhere above' on the short example) | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Target and exits | Other side of the range; exit earlier where the other side is likely to respond | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |
| Position size and daily loss limit | NOT STATED |  |
| When not to trade | Price has built value outside the range (then trade the breakout instead) | [Using Orderflow to Make $4000 in 1h](https://www.youtube.com/watch?v=9IliXww64uM) |

## Vague terms to define
- "Absorbed", "very strong volume reversal"
- Where exactly the edge is

## Suggestions (not from the video): 1-minute stock version
Claude's simplification for a long-only test on US stocks. Every number here is a starting guess, fixed before testing, not something the trader said. A result on this version says nothing about the original order flow method.

- **Range:** previous regular session's value area, with today opening inside
- **Entry:** a 5-minute bar trades below the value area low on at least 2 times the 20-bar average volume but closes back above it, in the upper half of the bar; buy next open
- **Stop:** low of that bar
- **Target:** previous point of control; exit 15:55

Shared settings: [[Stock test settings]].
