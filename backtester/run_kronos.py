#!/usr/bin/env python3
"""Options backtest with Kronos: as a filter on each strategy, or on its own.
Reads market data only; places no orders. Setup is in README.md."""
import argparse
import subprocess
from datetime import date

import kronos_signals as ks
import options as o
from engine import load_folder
from strategies import STRATEGIES

START = date(2024, 7, 1)  # Kronos was trained on data up to June 2024


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data_options_stock")
    p.add_argument("--kronos-dir", default="vendor/Kronos")
    p.add_argument("--model", default="NeoQuasar/Kronos-small")
    p.add_argument("--samples", type=int, default=5, help="forecast paths averaged; more is slower")
    p.add_argument("--strategy", choices=sorted(STRATEGIES) + ["kronos_only"])
    p.add_argument("--symbols", help="only these, for example SPY")
    p.add_argument("--min-move", type=float, default=0.0015, help="kronos_only: smallest forecast move")
    p.add_argument("--split", type=date.fromisoformat, default=date(2025, 7, 1))
    p.add_argument("--equity", type=float, default=2000)
    p.add_argument("--max-risk", type=float, default=500)
    p.add_argument("--half-spread", type=float, default=0.03)
    args = p.parse_args()

    data = load_folder(args.data)
    if args.symbols:
        wanted = args.symbols.split(",")
        missing = [s for s in wanted if s not in data]
        if missing:
            raise SystemExit(f"No data for {', '.join(missing)} in {args.data}")
        data = {s: data[s] for s in wanted}

    fetch = o.Alpaca()  # fail on missing keys before loading the model
    head = subprocess.run(["git", "-C", args.kronos_dir, "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    if head != ks.PINNED:
        print(f"WARNING: {args.kronos_dir} is not at the reviewed commit {ks.PINNED[:7]}.")
    predict = ks.load_predict(args.kronos_dir, args.model, args.samples)
    kronos = ks.Forecaster(data, predict, "kronos_cache/forecasts.jsonl",
                           f"{args.model}|{args.samples}|{head}")
    cfg = o.Account(args.equity, args.max_risk, half_spread=args.half_spread)

    runs = []  # (name, signals, {suffix: keep}, max_losses)
    for name, cls in STRATEGIES.items():
        if args.strategy in (None, name):
            sigs = [s for s in o.signals(cls, data) if s.entry_time.date() >= START]
            keeps = {"no-kronos": None, "kronos-30m": kronos.veto(30), "kronos-60m": kronos.veto(60)}
            runs.append((name, sigs, keeps, getattr(cls, "max_losses", None)))
    if args.strategy in (None, "kronos_only"):
        for minutes in (30, 60):
            runs.append(("kronos_only", ks.decision_signals(data, minutes, START),
                         {f"{minutes}m": kronos.veto(minutes, args.min_move)}, None))

    rows, everything = [], []
    for name, sigs, keeps, max_losses in runs:
        for suffix, keep in keeps.items():
            for kind in ("buy", "spread"):
                for expiry in ("0day", "week"):
                    label = f"{name} {suffix} {kind} {expiry}"
                    print(f"running {label} ({len(sigs):,} signals)...", flush=True)
                    trades, skipped = o.simulate(label, sigs, kind, expiry, fetch, cfg, max_losses, keep)
                    everything += trades
                    rows.append(o.evaluate(label, trades, skipped, args.split, cfg))
    o.report(rows, everything, args.split, "results/kronos.csv")


if __name__ == "__main__":
    main()
