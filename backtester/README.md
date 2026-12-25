# Stock backtester

Tests intraday, long-only rules on 1-minute stock bars. It places no orders.

## Run it (Mac)

From this folder:

    python3 -m venv .venv && source .venv/bin/activate
    python3 -m unittest discover -s tests          # expect: OK
    python3 make_sample_data.py                    # random prices, no key needed
    python3 backtest.py --data data_sample         # no strategy should pass

Real data comes from your Alpaca account. Use your **paper** keys:

    read -s ALPACA_API_KEY && export ALPACA_API_KEY          # paste key, press Return
    read -s ALPACA_SECRET_KEY && export ALPACA_SECRET_KEY    # paste secret, press Return
    python3 fetch_data.py                                    # SPY and 9 more, from 2019
    python3 backtest.py                                      # trades are saved in results/

To try one stock first: `python3 fetch_data.py --symbols SPY`.

## Strategies

| Name | Idea |
|---|---|
| opening_range_breakout | Break of the first 15 minutes' high on volume |
| vwap_pullback | Dip to VWAP in a stock holding above it |
| gap_down_reversal | Recovery after a gap down |

These three are Claude's own hypotheses from common public ideas, not from any video.

| Name | Simplified from |
|---|---|
| fabio_range_retest | Fabio Valentini's opening range retest |
| carmine_trapped_traders | Carmine Rosato's trapped traders reversal |
| andrea_failed_breakout | Andrea Cimi's failed breakout back into value |

These three are Claude's stock versions of setups taught in videos. They use
1-minute bars only, so the order flow those traders rely on is gone, and the
numbers are Claude's. A result says nothing about the original methods. The
exact rules are in `strategies.py`, and the sources are in
`brain/Trading Brain/Strategies/`.

## Assumptions

$25,000 account, 0.5% risk per trade, at most 4 positions of 25% each, no new
trades after a 1.5% losing day, $0.02 slippage per share each side, no
commission, flat by 15:55.

## Limits of the results

- The stock list was picked today, from companies that did well. That flatters
  long-only results.
- Prices are as traded, not split-adjusted. No position is held overnight, and
  gaps over 15% are skipped by the strategies that use yesterday's prices.
  Dividends also shift those levels slightly.
- The volume profile is estimated from 1-minute bars, not from every trade.
- Testing six strategies gives luck six chances. One pass is weak evidence.
- Early-close days are not handled separately and may include late trades.
- Taxes are not included, and real fills can be worse than modeled.
- 2024 onward is held out. If you change a rule after seeing it, it is no longer
  an honest test.
