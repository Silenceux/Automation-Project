import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import NY, Bar, Settings, day_trades, make  # noqa: E402
from strategies import EmaVwapCross  # noqa: E402

CFG = Settings(slippage=0.0)


def day(prices, date=4):
    """One flat 3-minute bar (three 1-minute bars) per price, from 9:30."""
    start = datetime(2024, 3, date, 9, 30, tzinfo=NY)
    return [Bar(start + timedelta(minutes=3 * i + m), p, p, p, p, 1000)
            for i, p in enumerate(prices) for m in range(3)]


def trades(prices, prior=(100.0,) * 20):
    bars = day(prices)
    return day_trades("t", "X", bars, make(EmaVwapCross, day(prior, date=1) if prior else None), CFG)


def at(trade):
    return trade.entry_time.strftime("%H:%M"), trade.exit_time.strftime("%H:%M"), trade.reason


class EmaVwapTests(unittest.TestCase):
    # Price is in 3-minute steps. The EMA crosses above VWAP on the close of step 12,
    # so the buy fills at step 13 (10:09), and crosses back below on step 15.
    QUIET = [100, 100.1, 100.1, 100.1, 100.3, 100.3] + [99.86] * 5
    UP, DOWN = [100.35] * 3, [99.86] * 5
    ONE_CROSS = QUIET + UP + DOWN

    def test_buys_after_cross_and_sells_after_cross_back(self):
        got = trades(self.ONE_CROSS)
        self.assertEqual([(at(t), t.entry, t.exit) for t in got],
                         [(("10:09", "10:18", "signal"), 100.35, 99.86)])

    def test_takes_every_cross(self):
        got = trades(self.ONE_CROSS + [100.4] * 3 + [99.91] * 5)
        self.assertEqual([t.reason for t in got], ["signal", "signal"])
        self.assertLess(got[0].exit_time, got[1].entry_time)

    def test_protective_stop(self):
        got = trades(self.QUIET + self.UP + [99.0] * 3)
        self.assertEqual([(t.reason, t.exit) for t in got], [("stop gap", 99.0)])

    def test_no_trade_without_previous_day(self):
        self.assertEqual(trades(self.ONE_CROSS, prior=None), [])

    def test_later_prices_do_not_change_an_earlier_trade(self):
        base = trades(self.ONE_CROSS)[0]
        changed = trades(self.ONE_CROSS[:17] + [150, 150])[0]  # step 16 is the sale
        self.assertEqual((at(base), base.entry, base.exit), (at(changed), changed.entry, changed.exit))


if __name__ == "__main__":
    unittest.main()
