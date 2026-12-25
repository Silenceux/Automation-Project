---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Austin McConnell - VWAP and EMA 9 cross]]"]
---
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | S&P 500 options, 3-minute chart | [00:00] said |
| Session hours | VWAP resets each session; trading hours NOT STATED | [00:37] said |
| Data needed (bars, trades, order book) | Bars | inferred |
| Entry condition, as a yes/no test | 9 EMA (close) crosses above session VWAP (OHLC4): buy calls. Crosses below: buy puts | [00:24] said, shown |
| Stop | NOT STATED |  |
| Target and exits | NOT STATED |  |
| Position size and daily loss limit | NOT STATED |  |
| When not to trade | NOT STATED |  |

## Vague terms to define
- A cross on a forming bar or a closed bar

## Suggestions (not from the video)
Testable on stocks as a signal only (not as options): after a 3-minute bar closes with the EMA newly above VWAP, buy; sell when it closes back below; flat by 15:55. The exit is Claude's, not Austin's.

Built as `ema_vwap_cross` in `backtester/`, with a 0.5% protective stop (also Claude's). Not yet run on real data.
