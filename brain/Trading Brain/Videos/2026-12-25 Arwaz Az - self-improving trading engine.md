---
type: video
source: https://www.instagram.com/p/DfWdUerE2lp/
creator: Arwaz Az (@arwazaz_)
studied: 2026-12-25
coverage: full (7 image slides and the caption)
---
## Summary
A design diagram for a system that trades, records, evaluates, proposes changes with AI agents, validates them and only then deploys. A blueprint, not working software.

## What it teaches
- Loop: trade, record, evaluate, improve, validate, repeat
- Record for every trade: strategy, entry, exit, size, slippage, commission, profit, worst and best price while open, exit reason
- Judge performance, risk and robustness together
- Change one thing as a new version, compare it with the old one
- "Never let AI approve its own strategy": [[Out-of-sample testing]], walk-forward, parameter stability and costs must all pass
- Only approved versions trade live, with a separate risk manager and monitoring

## Claims (not verified)
- Figures on slides 3 to 7 are mostly labeled "illustrative". Slide 1 shows 142 strategies tested and 8 approved with no such label. Treat all of them as mock-ups.
- Slide 4 blames high volatility for a weakness; slide 5 tests a filter for low volatility.
- Asks viewers to comment "ROADMAP".

## Strategies
None.

## Open questions
- Which parts are worth building? See Suggestions.

## Suggestions (not from the video)
- Already in the backtester: costs, a held-out period, a trade log.
- Worth adding next: worst and best price per trade, a parameter-stability check, walk-forward.
- Leave AI agents that rewrite strategies until then; many automatic versions raise the chance one passes by luck.
