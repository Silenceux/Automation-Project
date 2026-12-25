---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Carmine Rosato - 10 videos]]"]
---
## Rules as taught
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | S&P 500 futures; 20-tick footprint and heat map (not time based) | [This Is My EXACT Profitable Trading Strategy (FULL Course)](https://www.youtube.com/watch?v=j9ZuUlVGDr8); [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA) |
| Session hours | Mostly the first one to two hours; usually done by 11:00 to 11:30 ET | [5 Scalping Rules I've Learned After 10 Years Of Trading](https://www.youtube.com/watch?v=9KQJrCv0EhU) |
| Data needed (bars, trades, order book) | Footprint delta, heat map (passive orders), cumulative delta | [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA) |
| Entry condition, as a yes/no test | At a pre-marked level: heavy aggressive volume breaks a high (low), price makes no progress, the other side steps in; enter against the break | [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA); [After 10 Years Of Trading, These Are My Favorite Trading Setups](https://www.youtube.com/watch?v=03kQDH5Z9w8) |
| Stop | Just beyond the high or low of the failed break | [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA) |
| Target and exits | Where the trapped side hurts most: usually the day's low (high) | [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA) |
| Position size and daily loss limit | Stops trading after three losses on the same idea. Examples risk $1,500 to $4,300 (account size NOT STATED) | [5 Scalping Rules I've Learned After 10 Years Of Trading](https://www.youtube.com/watch?v=9KQJrCv0EhU); [My Favorite Order Flow Trading Setup (Step By Step)](https://www.youtube.com/watch?v=WKN28rbAFDA); [My Simple 5 Minute Scalping Strategy (Step By Step)](https://www.youtube.com/watch?v=4gMjmJb_3ec) |
| When not to trade | Middle of a balanced range; first test of a breakout level in a balanced market | [This Is My EXACT Profitable Trading Strategy (FULL Course)](https://www.youtube.com/watch?v=j9ZuUlVGDr8); [2 Stupid Simple Order Flow Setups (That Actually Work)](https://www.youtube.com/watch?v=YEuEKi6v0pQ) |

## Vague terms to define
- "Heavy" volume: judged as an outlier against the day, no number
- Which levels are "of interest"

## Suggestions (not from the video): 1-minute stock version
Claude's simplification for a long-only test on US stocks. Every number here is a starting guess, fixed before testing, not something the trader said. A result on this version says nothing about the original order flow method.

- **Levels:** previous day's low
- **Entry:** 09:35 to 11:30: a 1-minute bar trades below that low on at least 2 times the 20-bar average volume; within 10 bars a close back above it; buy next open
- **Stop:** lowest price of the sweep
- **Target:** the session high before the sweep, only if at least 2 times risk away
- **Management:** stop to break even once up 1 times risk; stop for the day after three losses


### Choices made when coding it
- The average volume uses up to 20 earlier bars from the same day (at least 5)
- Break even applies from the bar after price reaches 1 times risk
- The three-loss limit counts losses across all stocks that day
- Days that open more than 15% from the previous close are skipped

Shared settings: [[Stock test settings]].
