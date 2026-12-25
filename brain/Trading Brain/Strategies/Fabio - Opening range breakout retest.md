---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Fabio Valentini - 10 videos]]"]
---
## Rules as taught
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | NQ / US index futures. Range is the first 15, 30 or 60 minutes (30 is the usual choice) | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc); [5 Edges that refuse to die.](https://www.youtube.com/watch?v=StaphlRH8NQ) |
| Session hours | New York cash session | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |
| Data needed (bars, trades, order book) | Volume profile of the range. Order flow for model 2. First target comes from a paid DeepCharts model | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |
| Entry condition, as a yes/no test | Price breaks and holds outside the range, then retraces to the zone between value area edge and point of control; enter with the break. Model 2 also waits there for absorption, exhaustion or momentum | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |
| Stop | Invalid if a candle closes through the far value area edge (value area low for a long). Exact order placement NOT STATED | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |
| Target and exits | First target: DeepCharts 'protection level'; second further out. Reward about 2 to 2.5 times risk | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |
| Position size and daily loss limit | Conservative personal account: figures heard as 1.25% and 0.5% per trade (captions unclear) | [Exposing my Risk Management Protocol](https://www.youtube.com/watch?v=LQvv5xgy_ik) |
| When not to trade | While price is still inside the range there is no direction; only fade its edges | [The Simplest Orderflow Trading Model](https://www.youtube.com/watch?v=cUTsoU-15Tc) |

## Vague terms to define
- "Breaks": a wick, a close, and on which timeframe
- "Absorption", "exhaustion", "momentum" need volume and delta thresholds
- The protection level cannot be rebuilt

## Suggestions (not from the video): 1-minute stock version
Claude's simplification for a long-only test on US stocks. Every number here is a starting guess, fixed before testing, not something the trader said. A result on this version says nothing about the original order flow method.

- **Range:** 09:30 to 10:00 high and low; volume profile of those 30 minutes
- **Entry:** after a 1-minute close above the range high (10:00 to 12:00), price dips to the range's value area high but not below its point of control, then closes back above the value area high; buy next open
- **Stop:** 1-minute close below the range's value area low
- **Target:** 2 times risk, else exit 15:55


### Choices made when coding it
- The 10:00 to 12:00 window applies to the breakout; the retest can come later
- A dip below the point of control cancels the setup until a new breakout
- A close below the value area low exits at the next bar's open, so a loss can exceed the planned risk. There is no other stop

Shared settings: [[Stock test settings]].
