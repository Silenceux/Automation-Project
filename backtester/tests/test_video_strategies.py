import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import NY, Bar, Settings, Signal, Trade, apply_limits, make, simulate_day  # noqa: E402
from strategies import AndreaFailedBreakout, CarmineTrappedTraders, FabioRangeRetest  # noqa: E402
from volume_profile import value_area  # noqa: E402

CFG = Settings(slippage=0.0)


def day(rows, date=4):
    """rows of (open, high, low, close, volume), one per minute from 9:30."""
    t = datetime(2024, 3, date, 9, 30, tzinfo=NY)
    return [Bar(t + timedelta(minutes=i), *row) for i, row in enumerate(rows)]


def flat(n, price=100.0, volume=1000):
    return [(price, price + .02, price - .02, price, volume)] * n


def play(cls, rows, prior=None, cfg=CFG):
    return simulate_day("t", "X", day(rows), make(cls, prior), cfg)


# Yesterday: busiest at 100, value area roughly 99.0 to 101.0, low 98.95
YESTERDAY = day([(p, p + .05, p - .05, p, v) for p, v in
                 ((99, 2000), (99.5, 2000), (100, 5000), (100.5, 2000), (101, 2000))] * 4, date=1)


class ProfileTests(unittest.TestCase):
    def test_value_area_surrounds_busiest_price(self):
        val, poc, vah = value_area(YESTERDAY)
        self.assertAlmostEqual(poc, 100, delta=.05)
        self.assertTrue(98.9 < val < 99.6 < 100.4 < vah < 101.1)

    def test_no_volume_means_no_area(self):
        self.assertIsNone(value_area(day(flat(3, volume=0))))


class FabioTests(unittest.TestCase):
    # range 99-101 with most volume at 100.0-100.6
    OPENING = ([(99, 99.1, 99, 99, 500), (101, 101, 100.9, 101, 500)]
               + flat(14, 100.0, 3000) + flat(14, 100.6, 2000))

    def setup_rows(self, dip_low):
        return self.OPENING + [(100.9, 101.3, 100.9, 101.2, 1000),     # breakout
                               (101, 101, dip_low, 100.9, 1000),       # retest
                               (100.9, 101, 100.8, 100.9, 1000)]       # entry

    def test_buys_retest_of_value_area_high(self):
        t = play(FabioRangeRetest, self.setup_rows(100.5) + flat(3, 100.9))
        self.assertEqual(t.entry, 100.9)

    def test_no_trade_if_retest_falls_below_point_of_control(self):
        self.assertIsNone(play(FabioRangeRetest, self.setup_rows(99.8) + flat(3, 100.9)))

    def test_stop_needs_a_close_and_fills_at_next_open(self):
        rows = self.setup_rows(100.5) + [(100.9, 100.9, 99.0, 100.5, 1000),   # wick only
                                         (100.5, 100.5, 99.5, 99.6, 1000),    # closes below
                                         (99.4, 99.5, 99.3, 99.4, 1000)]
        t = play(FabioRangeRetest, rows)
        self.assertEqual((t.reason, t.exit), ("stop close", 99.4))


class CarmineTests(unittest.TestCase):
    def rows(self, sweep_volume=5000):
        return (flat(3, 101.0) + flat(3, 99.5)
                + [(99.2, 99.2, 98.8, 98.9, sweep_volume),   # below yesterday's low
                   (98.9, 99.1, 98.9, 99.05, 1000),          # back above
                   (99.05, 99.1, 99.0, 99.05, 1000)])        # entry

    def test_buys_reclaim_after_heavy_sweep(self):
        t = play(CarmineTrappedTraders, self.rows() + [(99.1, 101.5, 99.1, 101.4, 1000)], YESTERDAY)
        self.assertEqual((t.entry, t.reason), (99.05, "target"))

    def test_ignores_sweep_on_light_volume(self):
        self.assertIsNone(play(CarmineTrappedTraders, self.rows(1000) + flat(3, 99.05), YESTERDAY))

    def test_break_even_stop(self):
        t = play(CarmineTrappedTraders, self.rows() + [(99.1, 99.6, 99.1, 99.5, 1000),
                                                       (99.5, 99.5, 98.9, 99.0, 1000)], YESTERDAY)
        self.assertEqual((t.reason, t.exit), ("stop", t.entry))

    def test_skips_possible_split_days(self):
        halved = [(o / 2, h / 2, l / 2, c / 2, v) for o, h, l, c, v in self.rows()]
        self.assertIsNone(play(CarmineTrappedTraders, halved + flat(3, 49.5), YESTERDAY))

    def test_three_losses_end_the_day(self):
        start = datetime(2024, 3, 4, 10, 0, tzinfo=NY)

        def made(minute, pnl):
            at = start + timedelta(minutes=minute)
            return Trade("t", "X", at, at + timedelta(minutes=1), 1, 1, 1, pnl, 0, "stop")

        trades = [made(0, -1), made(5, -1), made(10, -1), made(15, 5)]
        self.assertEqual(len(apply_limits(trades, CFG, max_losses=3)), 3)


class AndreaTests(unittest.TestCase):
    def rows(self, minutes_below=10):
        return (flat(10, 100.0) + flat(minutes_below, 98.5) + flat(5, 99.8)
                + [(99.8, 99.8, 98.9, 99.7, 1000),     # dip to value area low
                   (99.7, 99.7, 99.6, 99.6, 1000)])    # entry

    def test_buys_retest_and_targets_point_of_control(self):
        t = play(AndreaFailedBreakout, self.rows() + flat(3, 100.2), YESTERDAY)
        self.assertEqual((t.entry, t.reason), (99.7, "target"))

    def test_too_long_outside_is_not_a_failed_breakout(self):
        self.assertIsNone(play(AndreaFailedBreakout, self.rows(70) + flat(3, 99.6), YESTERDAY))

    def test_must_open_inside_value(self):
        self.assertIsNone(play(AndreaFailedBreakout, flat(5, 102.0) + self.rows(), YESTERDAY))


if __name__ == "__main__":
    unittest.main()
