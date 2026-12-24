#!/usr/bin/env python3
"""Download 1-minute stock bars from Databento. Shows the price and asks first.

Needs DATABENTO_API_KEY in the environment and: pip install databento
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

SYMBOLS = "SPY,QQQ,AAPL,MSFT,NVDA,AMZN,META,TSLA,AMD,GOOGL"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--symbols", default=SYMBOLS)
    p.add_argument("--start", default="2019-01-01")
    p.add_argument("--end", default=(date.today() - timedelta(days=2)).isoformat())
    p.add_argument("--dataset", default="XNAS.ITCH", help="Nasdaq trades only, from 2018-05")
    p.add_argument("--out", default="data")
    args = p.parse_args()

    import databento as db

    client = db.Historical()  # reads DATABENTO_API_KEY
    query = dict(dataset=args.dataset, symbols=args.symbols.split(","), schema="ohlcv-1m",
                 start=args.start, end=args.end)
    print(f"Estimated cost: ${client.metadata.get_cost(**query):.2f}")
    if input("Download? Type yes: ").strip().lower() != "yes":
        raise SystemExit("Nothing downloaded.")

    df = client.timeseries.get_range(**query).to_df()
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    for symbol, rows in df.groupby("symbol"):
        rows = rows[["open", "high", "low", "close", "volume"]].rename_axis("ts")
        rows.to_csv(out / f"{symbol}.csv")
        print(f"{symbol}: {len(rows):,} bars")


if __name__ == "__main__":
    main()
