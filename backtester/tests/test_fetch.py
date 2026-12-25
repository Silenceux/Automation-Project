import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import engine  # noqa: E402
import fetch_data  # noqa: E402


def bar(t, price):
    return {"t": t, "o": price, "h": price + 1, "l": price - 1, "c": price, "v": 100, "n": 1, "vw": price}


def reply(bars, token=None):
    return io.BytesIO(json.dumps({"bars": {"SPY": bars}, "next_page_token": token}).encode())


def error(code):
    return HTTPError("u", code, "x", {}, io.BytesIO(b"denied"))


class FetchTest(unittest.TestCase):
    def run_fetch(self, replies):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(fetch_data, "urlopen", side_effect=replies) as opened, \
                mock.patch.object(fetch_data.time, "sleep"):
            out = Path(d)
            try:
                count = fetch_data.fetch_symbol("SPY", "2024-01-02", "2024-01-03", "sip", {}, out)
                days = engine.load_days(out / "SPY.csv") if count else []
            finally:
                self.files = [p.name for p in out.iterdir()]
        self.urls = [c.args[0].full_url for c in opened.call_args_list]
        return count, days

    def test_pages_are_joined_and_extended_hours_dropped(self):
        count, days = self.run_fetch([
            reply([bar("2024-01-02T13:00:00Z", 10), bar("2024-01-02T14:30:00Z", 11)], "abc"),
            reply([bar("2024-01-02T14:31:00Z", 12)])])
        self.assertEqual(count, 3)
        self.assertEqual([b.close for b in days[0]], [11, 12])
        self.assertIn("page_token=abc", self.urls[1])

    def test_rate_limit_is_retried(self):
        count, _ = self.run_fetch([error(429), reply([bar("2024-01-02T14:30:00Z", 11)])])
        self.assertEqual(count, 1)

    def test_bad_key_stops_and_leaves_no_csv(self):
        with self.assertRaises(SystemExit):
            self.run_fetch([error(403)])
        self.assertNotIn("SPY.csv", self.files)


if __name__ == "__main__":
    unittest.main()
