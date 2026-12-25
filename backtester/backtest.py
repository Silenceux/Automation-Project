#!/usr/bin/env python3
"""Run every strategy on every stock: python3 backtest.py --data data"""
import argparse
import csv
from datetime import date
from pathlib import Path

from engine import Settings, load_folder, run, stats
from strategies import STRATEGIES


def line(label, s):
    return (f"  {label:<14}{s['trades']:>6} trades  win {s['win_rate']:>5.1%}  P&L ${s['pnl']:>10,.0f}"
            f"  avg {s['avg_r']:>+5.2f}R  PF {s['profit_factor']:>4.2f}  max DD ${s['max_drawdown']:>8,.0f}")


def verdict(before, after):
    if after["trades"] < 100:
        return "NOT PROVEN: fewer than 100 out-of-sample trades"
    if before["pnl"] <= 0 or after["pnl"] <= 0 or after["profit_factor"] < 1.2:
        return "FAILED: not profitable enough in both periods"
    return "PASSED this screen: paper trade it before using money"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data")
    p.add_argument("--split", type=date.fromisoformat, default=date(2024, 1, 1),
                   help="dates from here on are out-of-sample")
    p.add_argument("--equity", type=float, default=25_000)
    p.add_argument("--slippage", type=float, default=0.02, help="dollars per share, each side")
    p.add_argument("--commission", type=float, default=0.0, help="dollars per share, each side")
    p.add_argument("--strategy", choices=sorted(STRATEGIES), help="run only this one")
    p.add_argument("--symbols", help="only these, for example SPY or SPY,QQQ")
    args = p.parse_args()

    cfg = Settings(equity=args.equity, slippage=args.slippage, commission=args.commission)
    data = load_folder(args.data)
    if args.symbols:
        wanted = args.symbols.split(",")
        missing = [s for s in wanted if s not in data]
        if missing:
            raise SystemExit(f"No data for {', '.join(missing)} in {args.data}")
        data = {s: data[s] for s in wanted}
    Path("results").mkdir(exist_ok=True)
    print(f"Stocks: {', '.join(data)}")
    for name, cls in STRATEGIES.items():
        if args.strategy and name != args.strategy:
            continue
        trades = run(name, cls, data, cfg)
        before = [t for t in trades if t.entry_time.date() < args.split]
        after = [t for t in trades if t.entry_time.date() >= args.split]
        print(f"\n{name}")
        print(line("in-sample", stats(before)))
        print(line("out-of-sample", stats(after)))
        for symbol in data:
            print(line(f"  {symbol} (oos)", stats([t for t in after if t.symbol == symbol])))
        print(f"  Verdict: {verdict(stats(before), stats(after))}")
        with open(f"results/{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(trades[0]._fields if trades else ["no trades"])
            w.writerows(trades)


if __name__ == "__main__":
    main()
