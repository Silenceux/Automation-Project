#!/usr/bin/env python3
"""Random price data with no edge in it, to check the engine runs.

A strategy should NOT make money on this. Results say nothing about real markets."""
import csv
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def main(out="data_sample"):
    rng = random.Random(7)
    Path(out).mkdir(exist_ok=True)
    for symbol in ("FAKE1", "FAKE2", "FAKE3"):
        price, day = 100.0, date(2023, 1, 2)
        with open(f"{out}/{symbol}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow("ts open high low close volume".split())
            while day < date(2025, 1, 1):
                if day.weekday() < 5:
                    price *= 1 + rng.gauss(0, 0.012)  # overnight gap
                    start = datetime(day.year, day.month, day.day, 9, 30,
                                     tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc)
                    for minute in range(390):
                        o = price
                        price *= 1 + rng.gauss(0, 0.0008)
                        hi = max(o, price) * (1 + abs(rng.gauss(0, 0.0003)))
                        lo = min(o, price) * (1 - abs(rng.gauss(0, 0.0003)))
                        w.writerow([(start + timedelta(minutes=minute)).isoformat(),
                                    f"{o:.2f}", f"{hi:.2f}", f"{lo:.2f}", f"{price:.2f}",
                                    rng.randint(500, 5000) * (5 if rng.random() < 0.03 else 1)])
                day += timedelta(days=1)
    print(f"Wrote {out}/")


if __name__ == "__main__":
    main()
