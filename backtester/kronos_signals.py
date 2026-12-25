"""Turns Kronos price forecasts into signals for the options backtest.

Only run_kronos.py needs the AI libraries; this file imports them on demand.
A forecast is made from 5-minute candles that had closed by the entry time.
"""
import json
import sys
from bisect import bisect_right
from datetime import datetime, time, timedelta
from pathlib import Path

from engine import Bar
from options import Sig

PINNED = "67b630e67f6a18c9e9be918d9b4337c960db1e9a"
CANDLE = timedelta(minutes=5)
LOOKBACK, STEPS = 512, 12  # candles read, candles forecast (one hour)
DECIDE = [time(h, 0) for h in (10, 11, 12, 13, 14)]  # for the forecast-only strategy


def candles(days):
    """1-minute regular-session days -> one list of 5-minute candles."""
    out = []
    for bars in days:
        groups = {}
        for b in bars:
            start = b.ts.replace(minute=b.ts.minute - b.ts.minute % 5, second=0, microsecond=0)
            groups.setdefault(start, []).append(b)
        for start, g in sorted(groups.items()):
            out.append(Bar(start, g[0].open, max(b.high for b in g), min(b.low for b in g),
                           g[-1].close, sum(b.volume for b in g)))
    return out


def next_times(last, n=STEPS):
    """The n regular-session candle times after `last` (holidays are not skipped)."""
    out = []
    while len(out) < n:
        last += CANDLE
        if last.time() >= time(16, 0):
            last = last.replace(hour=9, minute=30) + timedelta(days=1)
        while last.weekday() >= 5:
            last += timedelta(days=1)
        out.append(last)
    return out


class Forecaster:
    """predict(candles, future_times) -> forecast closes. Answers are saved to disk."""

    def __init__(self, data, predict, cache, tag):
        self.candles = {s: candles(days) for s, days in data.items()}
        self.ends = {s: [c.ts + CANDLE for c in v] for s, v in self.candles.items()}
        self.predict, self.tag = predict, tag
        self.path = Path(cache)
        self.path.parent.mkdir(exist_ok=True)
        self.saved = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                try:
                    key, value = json.loads(line)
                except ValueError:
                    continue  # a line cut off by an interrupted run
                self.saved[key] = value

    def closes(self, symbol, when):
        """(last closed price, forecast closes) as of `when`, or None without enough history."""
        n = bisect_right(self.ends[symbol], when)
        if n < LOOKBACK:
            return None
        past = self.candles[symbol][n - LOOKBACK:n]
        key = f"{self.tag}|{symbol}|{past[-1].ts.isoformat()}"
        if key not in self.saved:
            if any(abs(b.open / a.close - 1) > 0.15 for a, b in zip(past, past[1:])):
                return None  # likely a split inside the history
            self.saved[key] = [past[-1].close, self.predict(past, next_times(past[-1].ts))]
            with open(self.path, "a") as f:
                f.write(json.dumps([key, self.saved[key]]) + "\n")
        return self.saved[key]

    def veto(self, minutes, min_move=0.0):
        """A keep() for options.simulate: None if the forecast agrees with the signal."""
        def keep(sig):
            got = self.closes(sig.symbol, sig.entry_time)
            if got is None:
                return "no forecast"
            last, ahead = got
            move = ahead[minutes // 5 - 1] / last - 1
            move = move if sig.side == "C" else -move
            return None if move > 0 and move >= min_move else "forecast disagrees"
        return keep


def decision_signals(data, minutes, start):
    """Both directions at fixed times; veto() then keeps the one Kronos expects."""
    out = []
    for symbol, days in data.items():
        for bars in days:
            if bars[0].ts.date() < start:
                continue
            for b in bars:
                if b.ts.time() in DECIDE:
                    leave = b.ts + timedelta(minutes=minutes)
                    out += [Sig(symbol, side, b.ts, leave, "signal", b.open) for side in "CP"]
    return sorted(out, key=lambda s: (s.entry_time, s.symbol, s.side))


def load_predict(folder, name, samples):
    """The real model. Returns predict(candles, future_times)."""
    if not (Path(folder) / "model" / "kronos.py").exists():
        raise SystemExit(f"Kronos code not found in {folder} (see README.md).")
    sys.path.insert(0, str(Path(folder).resolve()))
    import pandas as pd
    import torch
    from model import Kronos, KronosPredictor, KronosTokenizer

    tokenizer = KronosTokenizer.from_pretrained("NeoQuasar/Kronos-Tokenizer-base").eval()
    model = Kronos.from_pretrained(name).eval()
    return adapter(KronosPredictor(model, tokenizer, max_context=LOOKBACK), samples, pd, torch)


def adapter(predictor, samples, pd, torch):
    def stamps(times):
        return pd.Series([t.replace(tzinfo=None) for t in times])

    def predict(past, future):
        torch.manual_seed(int(past[-1].ts.timestamp()))  # same question, same answer
        frame = pd.DataFrame([b[1:] for b in past], columns=list(Bar._fields[1:]))
        out = predictor.predict(frame, stamps([b.ts for b in past]), stamps(future), pred_len=len(future),
                                T=1.0, top_p=0.9, sample_count=samples, verbose=False)
        return [float(x) for x in out["close"]]
    return predict
