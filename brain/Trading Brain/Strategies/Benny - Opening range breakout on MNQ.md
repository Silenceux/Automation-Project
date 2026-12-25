---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Benny - automated opening range breakout]]"]
---
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | Micro E-mini Nasdaq futures, 15-minute chart | shown |
| Session hours | Range 9:30 to 9:45 ET; last entry and exit time NOT STATED | [00:25] said |
| Data needed (bars, trades, order book) | Bars with volume | inferred |
| Entry condition, as a yes/no test | A candle closes outside the range and passes ATR and relative volume filters | [00:27], [00:49] said, shown |
| Stop | Drawn by the script; rule NOT STATED | shown |
| Target and exits | Drawn by the script; rule NOT STATED | shown |
| Position size and daily loss limit | NOT STATED |  |
| When not to trade | Weak breakouts, by the unstated filters | [00:32] said |

## Vague terms to define
- "Weak or strong breakouts"
- ATR and relative volume thresholds

Related: [[Fabio - Opening range breakout retest]]. The backtester's `opening_range_breakout` is a similar idea with Claude's own numbers.
