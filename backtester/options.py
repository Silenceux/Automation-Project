#!/usr/bin/env python3
"""Backtest the strategies as option day trades. Reads market data only; places no orders.

Signals come from the stock chart. A bullish signal buys a call (or sells a put
spread). The same rules run on an upside-down copy of the chart give bearish
signals, which buy a put (or sell a call spread). Option prices are Alpaca's
1-minute trade bars, available since February 2024. Those bars have no bid and
ask, so the cost of crossing them is an assumption (--half-spread).
"""
import argparse
import csv
import hashlib
import json
import os
import time
from collections import namedtuple
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from engine import Bar, NY, Settings, day_trades, load_folder, make, stats
from fetch_data import get_page
from strategies import STRATEGIES

URL = "https://data.alpaca.markets/v1beta1/options/bars"
MINUTE = timedelta(minutes=1)
Sig = namedtuple("Sig", "symbol side entry_time exit_time reason price")  # side: "C" bullish, "P" bearish
Opt = namedtuple("Opt", "strategy symbol side entry_time exit_time contract entry exit pnl r reason stale")


def mirror(bars, k):
    """The chart upside down around k/2, so a long rule finds bearish setups."""
    return [Bar(b.ts, k - b.open, k - b.low, k - b.high, k - b.close, b.volume) for b in bars]


def signals(strategy_class, data):
    """Every bullish and bearish signal, in time order. No account limits here."""
    cfg = Settings(equity=1e12, slippage=0.0)  # size is decided later, on the option
    out = []
    for symbol, days in data.items():
        prior = None
        for bars in days:
            if prior and abs(bars[0].open / prior[-1].close - 1) > 0.15:
                prior = None  # likely a split: yesterday's prices do not compare
            k = 2 * (prior[-1].close if prior else bars[0].open)
            real = {b.ts: b.open for b in bars}
            for side, today, before in (("C", bars, prior),
                                        ("P", mirror(bars, k), mirror(prior, k) if prior else None)):
                for t in day_trades("", symbol, today, make(strategy_class, before), cfg):
                    out.append(Sig(symbol, side, t.entry_time, t.exit_time, t.reason, real[t.entry_time]))
            prior = bars
    return sorted(out, key=lambda s: (s.entry_time, s.symbol, s.side))


def expiries(day, kind):
    """"0day": today. "week": the first Friday at least 5 days out (Thursday if a holiday)."""
    if kind == "0day":
        return [day]
    friday = day + timedelta(days=5)
    friday += timedelta(days=(4 - friday.weekday()) % 7)
    return [friday, friday - timedelta(days=1)]


def strikes(price):
    """Listed strikes are unknown in advance: ask for every likely one near the price."""
    found = set()
    for step in (1, 2.5, 5):
        base = round(price / step) * step
        found.update(base + k * step for k in range(-4, 5))
    return sorted(s for s in found if s > 0)


def contract(root, expiry, side, strike):
    return f"{root}{expiry:%y%m%d}{side}{round(strike * 1000):08d}"


class Alpaca:
    """Option bars for one day, saved to disk so a rerun does not download them again."""

    def __init__(self, cache="option_cache", pause=0.35, get=get_page):
        key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
        if not key or not secret:
            raise SystemExit("Set ALPACA_API_KEY and ALPACA_SECRET_KEY first (see README.md).")
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
        self.cache, self.pause, self.get = Path(cache), pause, get
        self.cache.mkdir(exist_ok=True)

    def __call__(self, symbols, day):
        """{contract: [(time, open price), ...]}"""
        names = ",".join(sorted(symbols))
        path = self.cache / f"{day}_{hashlib.sha1(names.encode()).hexdigest()[:16]}.json"
        if path.exists():
            raw = json.loads(path.read_text())
        else:
            start = datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY).astimezone(timezone.utc)
            params = dict(symbols=names, timeframe="1Min", start=start.isoformat(),
                          end=(start + timedelta(minutes=390)).isoformat(), limit=10000, sort="asc")
            raw = {}
            while True:
                page = self.get(params, self.headers, url=URL)
                for name, bars in (page.get("bars") or {}).items():
                    raw.setdefault(name, []).extend([b["t"], b["o"]] for b in bars)
                time.sleep(self.pause)
                if not page.get("next_page_token"):
                    break
                params["page_token"] = page["next_page_token"]
            path.write_text(json.dumps(raw))
        return {n: [(datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY), o) for t, o in v]
                for n, v in raw.items()}


def chain(fetch, sig, expiry_kind):
    """The contracts that had already traded by the entry minute: {strike: (name, bars)}."""
    day = sig.entry_time.date()
    for expiry in expiries(day, expiry_kind):
        names = {contract(sig.symbol, expiry, side, s): (side, s)
                 for side in "CP" for s in strikes(sig.price)}
        found = {}
        for name, bars in fetch(list(names), day).items():
            if any(sig.entry_time - 5 * MINUTE <= t <= sig.entry_time for t, _ in bars):
                found[names[name]] = (name, bars)
        if found:
            return found
    return {}


def fill(bars, when):
    """First trade at or just after `when`."""
    return next((p for t, p in bars if when <= t <= when + 3 * MINUTE), None)


def leave(bars, entered, when):
    """(price, stale). Stale: no trade after `when`, so the last one is used."""
    later = next((p for t, p in bars if t >= when), None)
    if later is not None:
        return later, False
    earlier = [p for t, p in bars if t >= entered]
    return (earlier[-1], True) if earlier else (None, True)


def trade(strategy, sig, kind, found, cfg):
    """An Opt, or the reason the signal could not be traded."""
    # These exits are known at the bar's open; the others only during the bar.
    out = sig.exit_time if sig.reason in ("signal", "stop close", "stop gap") else sig.exit_time + MINUTE
    calls = sorted(s for side, s in found if side == "C")
    puts = sorted(s for side, s in found if side == "P")
    if kind == "buy":
        have = calls if sig.side == "C" else puts
        near = min(have, key=lambda s: abs(s - sig.price), default=None)
        if near is None or abs(near / sig.price - 1) > 0.02:
            return "no contract"
        name, bars = found[sig.side, near]
        first = fill(bars, sig.entry_time)
        if first is None:
            return "no price"
        paid = first + cfg.half_spread
        if paid * 100 > cfg.max_risk:
            return "too expensive"
        last, stale = leave(bars, sig.entry_time, out)
        if last is None:
            return "no price"
        got = max(0.0, last - cfg.half_spread)
        pnl = (got - paid) * 100 - 2 * cfg.fee
        return Opt(strategy, sig.symbol, sig.side, sig.entry_time, out, name, paid, got,
                   pnl, pnl / (paid * 100), sig.reason, stale)
    # Credit spread: sell the option near the price, buy one further out as the cap.
    side, have, away = ("P", puts, -1) if sig.side == "C" else ("C", calls, 1)
    width = max(1.0, 0.005 * sig.price)
    sold = min((s for s in have if (s - sig.price) * away >= 0), key=lambda s: abs(s - sig.price), default=None)
    if sold is None or abs(sold / sig.price - 1) > 0.02:
        return "no contract"
    bought = min((s for s in have if (s - sold) * away >= width), key=lambda s: abs(s - sold), default=None)
    if bought is None:
        return "no contract"
    (name, near_bars), (cap, far_bars) = found[side, sold], found[side, bought]
    a, b = fill(near_bars, sig.entry_time), fill(far_bars, sig.entry_time)
    if a is None or b is None:
        return "no price"
    wide = abs(sold - bought)
    credit = a - b - 2 * cfg.half_spread
    if not 0 < credit < wide:
        return "no credit"
    if (wide - credit) * 100 > cfg.max_risk:
        return "too expensive"
    (c, s1), (d, s2) = leave(near_bars, sig.entry_time, out), leave(far_bars, sig.entry_time, out)
    if c is None or d is None:
        return "no price"
    debit = min(wide, max(0.0, c - d)) + 2 * cfg.half_spread
    pnl = (credit - debit) * 100 - 4 * cfg.fee
    return Opt(strategy, sig.symbol, sig.side, sig.entry_time, out, f"{name}/{cap}", credit, debit,
               pnl, pnl / ((wide - credit) * 100), sig.reason, s1 or s2)


def simulate(name, sigs, kind, expiry_kind, fetch, cfg, max_losses=None, keep=None):
    """One account, one position at a time. Returns (trades, skip counts).
    keep(signal) may veto a signal by returning the reason as text."""
    taken, skipped, free_at, today, lost, losses = [], {}, None, None, 0.0, 0
    for sig in sigs:
        if sig.entry_time.date() != today:
            today, lost, losses = sig.entry_time.date(), 0.0, 0
        if free_at and sig.entry_time <= free_at and free_at.date() == today:
            continue
        if lost <= -cfg.equity * cfg.daily_loss_pct or (max_losses and losses >= max_losses):
            continue
        result = keep(sig) if keep else None
        if result is None:
            result = trade(name, sig, kind, chain(fetch, sig, expiry_kind), cfg)
        if isinstance(result, str):
            skipped[result] = skipped.get(result, 0) + 1
            continue
        taken.append(result)
        free_at = result.exit_time
        lost += result.pnl
        losses += result.pnl < 0
    return taken, skipped


Account = namedtuple("Account", "equity max_risk daily_loss_pct half_spread fee",
                     defaults=(2000.0, 500.0, 0.10, 0.03, 0.05))


def verdict(before, after, wiped):
    if wiped:
        return "FAILED: losses exceeded the whole account"
    if after["trades"] < 100:
        return "NOT PROVEN"
    if before["pnl"] <= 0 or after["pnl"] <= 0 or after["profit_factor"] < 1.2:
        return "FAILED"
    return "PASSED: paper trade next"


def evaluate(label, trades, skipped, split, cfg):
    """One result row for the report."""
    before = stats([t for t in trades if t.entry_time.date() < split])
    after = stats([t for t in trades if t.entry_time.date() >= split])
    wiped = stats(trades)["max_drawdown"] >= cfg.equity
    return (label, before, after, skipped, verdict(before, after, wiped), sum(t.stale for t in trades))


def report(rows, trades, split, path):
    """Print the rows ranked by out-of-sample win rate and save every trade."""
    print(f"\nRanked by out-of-sample win rate (from {split}). "
          "A high win rate can still lose money: read P&L too.")
    for label, before, after, skipped, result, stale in sorted(rows, key=lambda r: -r[2]["win_rate"]):
        print(f"\n{label}: {result}")
        for period, s in (("in", before), ("out", after)):
            print(f"  {period:<4}{s['trades']:>6} trades  win {s['win_rate']:>6.1%}  P&L ${s['pnl']:>9,.0f}"
                  f"  PF {s['profit_factor']:>4.2f}  worst drop ${s['max_drawdown']:>7,.0f}")
        print(f"  skipped: {skipped or 'none'}; exits priced from an old trade: {stale}")
    Path(path).parent.mkdir(exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(Opt._fields)
        w.writerows(trades)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data_options_stock")
    p.add_argument("--split", type=date.fromisoformat, default=date(2025, 7, 1),
                   help="dates from here on are out-of-sample")
    p.add_argument("--equity", type=float, default=2000)
    p.add_argument("--max-risk", type=float, default=500, help="most one trade can lose, in dollars")
    p.add_argument("--half-spread", type=float, default=0.03, help="dollars per share, each leg, each side")
    p.add_argument("--strategy", choices=sorted(STRATEGIES))
    args = p.parse_args()

    cfg = Account(args.equity, args.max_risk, half_spread=args.half_spread)
    data = load_folder(args.data)
    data = {s: [d for d in days if d[0].ts.date() >= date(2024, 2, 1)] for s, days in data.items()}
    fetch = Alpaca()
    rows, everything = [], []
    for name, cls in STRATEGIES.items():
        if args.strategy and name != args.strategy:
            continue
        sigs = signals(cls, data)
        for kind in ("buy", "spread"):
            for expiry in ("0day", "week"):
                label = f"{name} {kind} {expiry}"
                print(f"running {label} ({len(sigs):,} signals)...", flush=True)
                trades, skipped = simulate(label, sigs, kind, expiry, fetch, cfg,
                                           getattr(cls, "max_losses", None))
                everything += trades
                rows.append(evaluate(label, trades, skipped, args.split, cfg))

    report(rows, everything, args.split, "results/options.csv")


if __name__ == "__main__":
    main()
