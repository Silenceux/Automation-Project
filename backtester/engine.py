"""Intraday, long-only stock backtester. Standard library only.

Rules that keep results honest:
- A strategy sees one bar at a time, so it cannot read the future.
- A signal on a bar's close is filled at the NEXT bar's open, plus slippage.
- If one bar touches both the stop and the target, the stop is assumed first.
- A bar that opens below the stop fills at that open, not at the stop.
- Every position is closed by 15:55 New York time.
"""
import csv
from collections import namedtuple
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
Bar = namedtuple("Bar", "ts open high low close volume")
# Give target OR target_r. close_stop: exit only after a bar CLOSES below the stop.
# breakeven_r: once up this many R, move the stop to the entry price.
# min_r: skip the trade if the target is closer than this many R.
Signal = namedtuple("Signal", "stop target target_r close_stop breakeven_r min_r",
                    defaults=(False, None, None))
Trade = namedtuple("Trade", "strategy symbol entry_time exit_time entry exit shares pnl r reason")
Settings = namedtuple(
    "Settings",
    "equity risk_pct max_position_pct max_open daily_loss_pct slippage commission",
    defaults=(25_000.0, 0.005, 0.25, 4, 0.015, 0.02, 0.0),
)
OPEN, CLOSE, FLAT_BY = time(9, 30), time(16, 0), time(15, 55)


def load_days(path):
    """CSV (ts,open,high,low,close,volume) -> list of regular-session days."""
    days = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            ts = datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).astimezone(NY)
            if OPEN <= ts.time() < CLOSE:
                bar = Bar(ts, *(float(row[k]) for k in ("open", "high", "low", "close", "volume")))
                days.setdefault(ts.date(), []).append(bar)
    return [sorted(days[d]) for d in sorted(days)]


def simulate_day(name, symbol, bars, strategy, cfg):
    """The day's first trade for one symbol, or None."""
    trades = day_trades(name, symbol, bars, strategy, cfg)
    return trades[0] if trades else None


def day_trades(name, symbol, bars, strategy, cfg):
    """One trade per symbol per day, unless the strategy sets repeats = True.
    A strategy with an exit_now flag is also fed the bars while a trade is open,
    and the trade is sold at the next open after a bar that sets the flag."""
    trades, i = [], 0
    repeats = getattr(strategy, "repeats", False)
    exit_when = None
    if hasattr(strategy, "exit_now"):
        def exit_when(bar):
            strategy.on_bar(bar)
            return strategy.exit_now
    while i < len(bars) - 1:
        bar = bars[i]
        if bar.ts.time() >= FLAT_BY:
            break
        signal = strategy.on_bar(bar)
        i += 1
        if signal is None:
            continue
        nxt = bars[i]
        if nxt.ts.time() >= FLAT_BY:
            break
        if nxt.open <= signal.stop:
            if repeats:
                continue
            break
        entry = nxt.open + cfg.slippage
        risk = entry - signal.stop
        target = signal.target if signal.target is not None else entry + signal.target_r * risk
        if signal.min_r and target - entry < signal.min_r * risk:
            continue  # target too close: wait for another setup
        if target <= entry:
            break
        shares = int(min(cfg.equity * cfg.risk_pct / risk, cfg.equity * cfg.max_position_pct / entry))
        if shares < 1:
            break
        breakeven = (entry + signal.breakeven_r * risk, entry) if signal.breakeven_r else None
        exit_bar, price, reason = _exit(bars[i:], signal.stop, target,
                                        signal.close_stop, breakeven, exit_when)
        exit_price = price - cfg.slippage
        pnl = (exit_price - entry) * shares - 2 * cfg.commission * shares
        trades.append(Trade(name, symbol, nxt.ts, exit_bar.ts, entry, exit_price, shares,
                            pnl, pnl / (risk * shares), reason))
        if not repeats:
            break
        # The exit bar has not been shown to the strategy yet: resume there.
        i = next(k for k in range(i, len(bars)) if bars[k] is exit_bar)
    return trades


def _exit(bars, stop, target, close_stop=False, breakeven=None, exit_when=None):
    """breakeven is (trigger price, new stop). The new stop applies from the next bar."""
    for n, bar in enumerate(bars):
        if not close_stop:
            if n and bar.open <= stop:
                return bar, bar.open, "stop gap"
            if bar.low <= stop:
                return bar, stop, "stop"
        if n and bar.open >= target:
            return bar, bar.open, "target"
        if bar.high >= target:
            return bar, target, "target"
        if bar.ts.time() >= FLAT_BY:
            return bar, bar.close, "end of day"
        if close_stop and bar.close < stop and n + 1 < len(bars):
            return bars[n + 1], bars[n + 1].open, "stop close"
        if exit_when and exit_when(bar) and n + 1 < len(bars):
            return bars[n + 1], bars[n + 1].open, "signal"
        if breakeven and bar.high >= breakeven[0]:
            stop = max(stop, breakeven[1])
    return bars[-1], bars[-1].close, "end of day"


def apply_limits(trades, cfg, max_losses=None):
    """Account-wide limits, using only what was known at each entry time."""
    taken = []
    for trade in sorted(trades, key=lambda t: (t.entry_time, t.symbol)):
        today = [t for t in taken if t.entry_time.date() == trade.entry_time.date()]
        open_now = sum(t.exit_time >= trade.entry_time for t in today)
        closed = [t for t in today if t.exit_time < trade.entry_time]
        lost = sum(t.pnl for t in closed)
        if max_losses and sum(t.pnl < 0 for t in closed) >= max_losses:
            continue
        if open_now < cfg.max_open and lost > -cfg.equity * cfg.daily_loss_pct:
            taken.append(trade)
    return taken


def make(strategy_class, prior):
    """A fresh strategy for one day. prior is the previous day's bars, or None."""
    if getattr(strategy_class, "needs_prior_day", False):
        return strategy_class(prior)
    return strategy_class(prior[-1].close if prior else None)


def run(name, strategy_class, data, cfg):
    """data: {symbol: days}. Returns the trades the account would have taken."""
    trades = []
    for symbol, days in data.items():
        prior = None
        for bars in days:
            trades += day_trades(name, symbol, bars, make(strategy_class, prior), cfg)
            prior = bars
    by_day = {}
    for t in trades:
        by_day.setdefault(t.entry_time.date(), []).append(t)
    max_losses = getattr(strategy_class, "max_losses", None)
    return [t for d in sorted(by_day) for t in apply_limits(by_day[d], cfg, max_losses)]


def load_folder(folder):
    files = sorted(Path(folder).glob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV files in {folder}")
    return {f.stem: load_days(f) for f in files}


def stats(trades):
    wins = sum(t.pnl for t in trades if t.pnl > 0)
    losses = -sum(t.pnl for t in trades if t.pnl < 0)
    equity = peak = drawdown = 0.0
    for t in sorted(trades, key=lambda t: t.exit_time):
        equity += t.pnl
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    n = len(trades)
    return {
        "trades": n,
        "win_rate": sum(t.pnl > 0 for t in trades) / n if n else 0.0,
        "pnl": equity,
        "avg_r": sum(t.r for t in trades) / n if n else 0.0,
        "profit_factor": wins / losses if losses else (float("inf") if wins else 0.0),
        "max_drawdown": drawdown,
    }
