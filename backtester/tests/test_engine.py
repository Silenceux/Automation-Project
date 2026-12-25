import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import NY, Bar, Settings, Signal, Trade, apply_limits, make, simulate_day, stats  # noqa: E402
from strategies import STRATEGIES  # noqa: E402

CFG = Settings(slippage=0.0)


def bars(*ohlc, start=(10, 0)):
    t = datetime(2024, 3, 4, *start, tzinfo=NY)
    return [Bar(t + timedelta(minutes=i), *row, 1000) for i, row in enumerate(ohlc)]


class BuyFirstBar:
    def __init__(self, stop=99.0, target=102.0):
        self.signal, self.seen = Signal(stop, target, None), 0

    def on_bar(self, bar):
        self.seen += 1
        return self.signal if self.seen == 1 else None


def trade(day_bars, cfg=CFG, **kw):
    return simulate_day("t", "X", day_bars, BuyFirstBar(**kw), cfg)


class EngineTests(unittest.TestCase):
    def test_fills_at_next_open_not_signal_close(self):
        t = trade(bars((100, 100, 100, 100), (100.5, 100.6, 100.4, 100.5)))
        self.assertEqual(t.entry, 100.5)

    def test_stop_wins_when_one_bar_hits_both(self):
        t = trade(bars((100, 100, 100, 100), (100, 103, 98, 101)))
        self.assertEqual((t.reason, t.exit), ("stop", 99.0))

    def test_gap_through_stop_fills_at_open(self):
        t = trade(bars((100, 100, 100, 100), (100, 100, 100, 100), (97, 97, 96, 97)))
        self.assertEqual((t.reason, t.exit), ("stop gap", 97))

    def test_closed_at_1555(self):
        day = bars(*[(100, 100, 100, 100)] * 10, start=(15, 50))
        t = trade(day)
        self.assertEqual((t.reason, t.exit_time.minute), ("end of day", 55))

    def test_size_respects_position_cap(self):
        t = trade(bars((100, 100, 100, 100), (100, 100, 100, 100)))
        self.assertEqual(t.shares, 62)  # 25% of 25,000 at $100

    def test_costs_reduce_profit(self):
        day = bars((100, 100, 100, 100), (100, 102.5, 100, 102))
        free = trade(day)
        paid = trade(day, Settings(slippage=0.05, commission=0.01))
        self.assertLess(paid.pnl, free.pnl)

    def test_daily_loss_limit_blocks_later_entries(self):
        t0 = datetime(2024, 3, 4, 10, 0, tzinfo=NY)
        def made(minute, pnl):
            at = t0 + timedelta(minutes=minute)
            return Trade("t", "X", at, at + timedelta(minutes=1), 1, 1, 1, pnl, 0, "stop")
        kept = apply_limits([made(0, -400), made(5, 50)], CFG)
        self.assertEqual(len(kept), 1)

    def test_signals_do_not_change_when_the_future_does(self):
        base = [(100 + (i % 7) * .1, 100.9, 99.9, 100 + (i % 5) * .2) for i in range(200)]
        changed = base[:150] + [(50, 51, 49, 50)] * 50
        for cls in STRATEGIES.values():
            yesterday = bars(*[(103, 103.5, 100, 103)] * 30, start=(9, 30))
            a, b = make(cls, yesterday), make(cls, yesterday)
            for x, y in zip(bars(*base, start=(9, 30))[:150], bars(*changed, start=(9, 30))[:150]):
                self.assertEqual(a.on_bar(x), b.on_bar(y))

    def test_stats(self):
        t = trade(bars((100, 100, 100, 100), (100, 100, 98, 99)))
        self.assertEqual(stats([t])["profit_factor"], 0.0)
        self.assertGreater(stats([t])["max_drawdown"], 0)


if __name__ == "__main__":
    unittest.main()
