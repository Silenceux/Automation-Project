---
type: strategy
status: incomplete
sources: ["[[2026-12-25 Fabio Valentini - 10 videos]]"]
---
## Rules as taught
| Field | Rule | Source |
|---|---|---|
| Market and timeframe | US index futures; daily cash-session volume profile for bias | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Session hours | New York cash session | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Data needed (bars, trades, order book) | Volume profile, delta, large-trade prints | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Entry condition, as a yes/no test | Price is accepted outside the previous value area; mark the large trades and delta at the last swing (stronger if it lines up with the value area edge); enter on the retest when aggression returns | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Stop | Beyond the marked area | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Target and exits | Prior swing; 2 to 5 times risk | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |
| Position size and daily loss limit | NOT STATED |  |
| When not to trade | Against the profile bias | [The Only Orderflow Guide You'll Ever Need](https://www.youtube.com/watch?v=Pz8f0wWW12M) |

## Vague terms to define
- "Accepted": how long or how much volume outside the value area
- "Large trades" and "aggression" sizes

## Suggestions (not from the video): 1-minute stock version
Claude's simplification for a long-only test on US stocks. Every number here is a starting guess, fixed before testing, not something the trader said. A result on this version says nothing about the original order flow method.

- **Bias:** stock holds above the previous day's value area high for 30 minutes (every 1-minute close)
- **Entry:** first return to within 0.1% of that level, then a green 1-minute bar with volume at least 2 times the 20-bar average; buy next open
- **Stop:** low of that bar
- **Target:** prior intraday high if at least 2 times risk, else 2 times risk; exit 15:55

Shared settings: [[Stock test settings]].
