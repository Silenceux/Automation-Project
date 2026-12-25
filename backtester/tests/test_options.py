import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import options as o  # noqa: E402
from engine import NY, Bar  # noqa: E402

T = datetime(2024, 3, 4, 10, 0, tzinfo=NY)
CFG = o.Account(half_spread=0.0, fee=0.0)


def at(minute):
    return T + timedelta(minutes=minute)


def sig(side="C", price=100.0, reason="signal"):
    return o.Sig("X", side, T, at(5), reason, price)


def found(**prices):
    """C100=(entry, exit) -> the chain trade() reads."""
    return {(k[0], float(k[1:])): (k, [(at(0), a), (at(5), b), (at(6), b)]) for k, (a, b) in prices.items()}


class Contracts(unittest.TestCase):
    def test_symbol(self):
        self.assertEqual(o.contract("SPY", date(2025, 3, 14), "C", 560), "SPY250314C00560000")

    def test_week_expiry_is_a_friday_at_least_five_days_out(self):
        for n in range(1, 8):
            day = date(2024, 3, n)
            friday = o.expiries(day, "week")[0]
            self.assertTrue(friday.weekday() == 4 and 5 <= (friday - day).days <= 11)
        self.assertEqual(o.expiries(date(2024, 3, 4), "0day"), [date(2024, 3, 4)])

    def test_strike_choice_ignores_contracts_that_only_trade_later(self):
        name, later = o.contract("X", T.date(), "C", 100), o.contract("X", T.date(), "C", 101)
        got = o.chain(lambda names, day: {name: [(at(0), 1.0)], later: [(at(2), 1.0)]}, sig(), "0day")
        self.assertEqual(list(got), [("C", 100)])


class Fills(unittest.TestCase):
    def test_long_call(self):
        t = o.trade("s", sig(), "buy", found(C100=(2.0, 2.5)), CFG)
        self.assertEqual((t.entry, t.exit, t.pnl), (2.0, 2.5, 50.0))

    def test_bearish_signal_buys_the_put(self):
        t = o.trade("s", sig("P"), "buy", found(C100=(2.0, 2.5), P100=(2.0, 1.0)), CFG)
        self.assertEqual((t.contract, t.pnl), ("P100", -100.0))

    def test_too_expensive_for_the_account(self):
        self.assertEqual(o.trade("s", sig(), "buy", found(C100=(6.0, 7.0)), CFG), "too expensive")

    def test_put_credit_spread(self):
        t = o.trade("s", sig(), "spread", found(P100=(2.0, 1.2), P99=(1.5, 1.0)), CFG)
        self.assertEqual(t.contract, "P100/P99")
        self.assertAlmostEqual(t.pnl, (0.5 - 0.2) * 100)
        self.assertAlmostEqual(t.r, 0.3 / 0.5)

    def test_costs_are_charged(self):
        t = o.trade("s", sig(), "buy", found(C100=(2.0, 2.0)), o.Account(half_spread=0.03, fee=0.05))
        self.assertAlmostEqual(t.pnl, -6.10)

    def test_intrabar_stop_fills_the_next_minute(self):
        chain = {("C", 100.0): ("C100", [(at(0), 2.0), (at(5), 9.0), (at(6), 1.5)])}
        self.assertEqual(o.trade("s", sig(reason="stop"), "buy", chain, CFG).exit, 1.5)


class Signals(unittest.TestCase):
    def test_falling_chart_gives_bearish_signal(self):
        start = datetime(2024, 3, 4, 9, 30, tzinfo=NY)
        prices = [100] * 15 + [99] * 5   # breaks below the opening range
        bars = [Bar(start + timedelta(minutes=i), p, p + .02, p - .02, p, 1000 if i < 15 else 5000)
                for i, p in enumerate(prices)]
        got = o.signals(o.STRATEGIES["opening_range_breakout"], {"X": [bars]})
        self.assertEqual([(s.side, s.price) for s in got], [("P", 99)])


class Downloads(unittest.TestCase):
    def test_pages_are_joined_and_cached(self):
        pages = [{"bars": {"A": [{"t": "2024-03-04T15:00:00Z", "o": 1}]}, "next_page_token": "n"},
                 {"bars": {"A": [{"t": "2024-03-04T15:01:00Z", "o": 2}]}}]
        calls = []
        keys = {"ALPACA_API_KEY": "k", "ALPACA_SECRET_KEY": "s"}
        with tempfile.TemporaryDirectory() as d, mock.patch.dict("os.environ", keys):
            src = o.Alpaca(d, pause=0, get=lambda *a, **k: calls.append(1) or pages[len(calls) - 1])
            first, again = src(["A"], date(2024, 3, 4)), src(["A"], date(2024, 3, 4))
        self.assertEqual(([p for _, p in first["A"]], len(calls)), ([1, 2], 2))
        self.assertEqual(first, again)


if __name__ == "__main__":
    unittest.main()
