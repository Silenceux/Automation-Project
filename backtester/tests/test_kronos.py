import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kronos_signals as ks  # noqa: E402
import options as o  # noqa: E402
from engine import NY, Bar  # noqa: E402


def session(day, price=100.0, minutes=390):
    start = datetime(2024, 7, day, 9, 30, tzinfo=NY)
    return [Bar(start + timedelta(minutes=i), price, price, price, price, 10) for i in range(minutes)]


DAYS = [session(d) for d in (1, 2, 3, 5, 8, 9, 10, 11)]  # 78 candles a day


class Candles(unittest.TestCase):
    def test_five_minute_grouping(self):
        got = ks.candles([session(1)])
        self.assertEqual((len(got), got[0].volume, got[-1].ts.strftime("%H:%M")), (78, 50, "15:55"))

    def test_future_times_skip_night_and_weekend(self):
        got = ks.next_times(datetime(2024, 7, 5, 15, 50, tzinfo=NY), 3)
        self.assertEqual([t.strftime("%d %H:%M") for t in got], ["05 15:55", "08 09:30", "08 09:35"])


class Forecasts(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.seen = []

    def forecaster(self, path=("rising",)):
        def predict(past, future):
            self.seen.append((past, future))
            return [101.0] * 6 + [99.0] * 6  # up at 30 minutes, down at 60
        return ks.Forecaster({"X": DAYS}, predict, f"{self.dir.name}/c.jsonl", "t")

    def test_uses_only_candles_closed_by_entry_time(self):
        when = DAYS[-1][33].ts  # 10:03
        self.forecaster().closes("X", when)
        past, future = self.seen[0]
        self.assertEqual((len(past), past[-1].ts.strftime("%H:%M")), (ks.LOOKBACK, "09:55"))
        self.assertLessEqual(past[-1].ts + ks.CANDLE, when)
        self.assertEqual(future[0].strftime("%H:%M"), "10:00")

    def test_too_little_history(self):
        self.assertIsNone(self.forecaster().closes("X", DAYS[0][100].ts))

    def test_filter_follows_direction_and_horizon(self):
        sig = o.Sig("X", "C", DAYS[-1][30].ts, DAYS[-1][60].ts, "signal", 100.0)
        f = self.forecaster()
        self.assertIsNone(f.veto(30)(sig))
        self.assertEqual(f.veto(60)(sig), "forecast disagrees")
        self.assertIsNone(f.veto(60)(sig._replace(side="P")))
        self.assertEqual(f.veto(30, min_move=0.02)(sig), "forecast disagrees")
        self.assertEqual(len(self.seen), 1)  # one forecast served every question

    def test_saved_forecasts_are_reused_after_a_restart(self):
        self.forecaster().closes("X", DAYS[-1][30].ts)
        Path(f"{self.dir.name}/c.jsonl").open("a").write('["cut off')
        self.forecaster().closes("X", DAYS[-1][30].ts)
        self.assertEqual(len(self.seen), 1)

    def test_vetoed_signal_downloads_nothing(self):
        sig = o.Sig("X", "C", DAYS[-1][30].ts, DAYS[-1][60].ts, "signal", 100.0)
        def fetch(*a):
            raise AssertionError("downloaded")
        trades, skipped = o.simulate("t", [sig], "buy", "0day", fetch, o.Account(), keep=self.forecaster().veto(60))
        self.assertEqual((trades, skipped), ([], {"forecast disagrees": 1}))

    def test_decision_times(self):
        got = ks.decision_signals({"X": DAYS[-1:]}, 30, date(2024, 7, 1))
        self.assertEqual(len(got), 10)
        self.assertEqual(got[0].exit_time - got[0].entry_time, timedelta(minutes=30))


if __name__ == "__main__":
    unittest.main()
