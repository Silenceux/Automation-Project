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

## The SPY test of the EMA and VWAP cross

    python3 fetch_data.py --symbols SPY
    python3 backtest.py --strategy ema_vwap_cross --symbols SPY

3-minute bars. Buy at the next minute's open after the 9 EMA crosses above the
session VWAP. This entry is Austin McConnell's. The rest is Claude's, because the
video gives no exit: sell after the EMA closes back below VWAP, protective stop
0.5% under the signal price, every cross taken, flat by 15:55. His put side is
left out (no short selling), and options are not modeled, so this says nothing
about his options results.

## Options day-trade test

    python3 fetch_data.py --start 2024-01-25 --out data_options_stock --symbols SPY,AAPL,MSFT,NVDA,AMZN,META,TSLA,AMD,GOOGL
    python3 options.py --strategy ema_vwap_cross      # one strategy first
    python3 options.py                                # all of them; can take hours

Each strategy is run four ways: buying a call or put, or selling a credit
spread; expiring the same day, or on a Friday at least five days out. Same-day
contracts exist only on some days for single stocks, so those are skipped.
Bearish signals are the same rules on an upside-down copy of the chart.

Assumptions to check: $2,000 account (`--equity`), at most $500 at risk per
trade (`--max-risk`), one position at a time, no new trades after losing 10% in
a day, $0.03 per share per leg per side for the bid-ask spread (`--half-spread`),
$0.05 per contract per side in fees. Option prices start February 2024.
Out-of-sample starts July 2025 (`--split`).

Results are ranked by win rate. That is not the same as profit: credit spreads
tend to win small and lose bigger. Seven strategies run four ways is 28 tries,
so one pass can easily be luck. Early assignment is not modeled, and whether
your broker allows spreads on a small account needs checking with them.

## Kronos (AI price forecast)

[Kronos](https://github.com/shiyu-coder/Kronos) (MIT license) forecasts the next
candles. Nothing shows yet that it helps day trading. Setup needs Python 3.10 or
newer (macOS's built-in one is older) and a few GB of disk:

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements-kronos.txt
    git clone https://github.com/shiyu-coder/Kronos vendor/Kronos
    git -C vendor/Kronos checkout 67b630e67f6a18c9e9be918d9b4337c960db1e9a
    python3 run_kronos.py --strategy ema_vwap_cross --symbols SPY

That commit is the version whose model code was read before adding it. The model
weights download from Hugging Face on the first run. Use the option stock data
and keys from the section above.

Each strategy is run without Kronos, then taking only signals where the 30 or 60
minute forecast agrees. `--strategy kronos_only` trades the forecast alone: at
10:00, 11:00, 12:00, 13:00 and 14:00, if it expects a move of 0.15% or more.
Forecasts use 5-minute candles that had already closed, the last 512 of them.

Kronos was trained on data up to June 2024 (its paper), so trades start July
2024. A later model release could include newer data and make results look
better than they are. Seven strategies give 84 combinations and `kronos_only`
8 more: expect some to look good by luck. Compare each with its no-Kronos row.
Forecasts are slow and saved in `kronos_cache/`; start with one symbol. On a
4-core Linux machine without a graphics chip, a model the size of Kronos-small
took about 7 seconds a forecast, or 2 with `--samples 1` (noisier). One symbol
from July 2024 needs a few thousand forecasts, so expect hours. A Mac's speed
has not been measured. Check that `python3 --version` shows 3.10 or newer.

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
- Testing seven strategies gives luck seven chances. One pass is weak evidence.
- Early-close days are not handled separately and may include late trades.
- Taxes are not included, and real fills can be worse than modeled.
- 2024 onward is held out. If you change a rule after seeing it, it is no longer
  an honest test.
