#!/usr/bin/env python3
"""Download 1-minute stock bars from Alpaca. It only reads market data.

Needs your PAPER keys in ALPACA_API_KEY and ALPACA_SECRET_KEY.
"""
import argparse
import csv
import json
import os
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

URL = "https://data.alpaca.markets/v2/stocks/bars"
SYMBOLS = "SPY,QQQ,AAPL,MSFT,NVDA,AMZN,META,TSLA,AMD,GOOGL"
FIELDS = {"ts": "t", "open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"}


def get_page(params, headers, tries=6, url=URL):
    """One page of bars. Waits and retries on rate limits and server errors."""
    for attempt in range(tries):
        try:
            with urlopen(Request(f"{url}?{urlencode(params)}", headers=headers), timeout=60) as r:
                return json.load(r)
        except HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise SystemExit(f"Alpaca refused the request ({e.code}): {e.read().decode()[:300]}")
            problem = f"HTTP {e.code}"
        except (URLError, TimeoutError, ConnectionError) as e:
            problem = str(e)
        if attempt < tries - 1:
            time.sleep(min(60, 5 * 2 ** attempt))
    raise SystemExit(f"Gave up after {tries} tries: {problem}")


def fetch_symbol(symbol, start, end, feed, headers, out, pause=0.35):
    """Write out/SYMBOL.csv. The file appears only if the whole download worked."""
    params = dict(symbols=symbol, timeframe="1Min", start=start, end=end, feed=feed,
                  adjustment="raw", limit=10000, sort="asc")
    part = out / f"{symbol}.part"
    count = 0
    with open(part, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        while True:
            page = get_page(params, headers)
            for bar in (page.get("bars") or {}).get(symbol, []):
                writer.writerow([bar[key] for key in FIELDS.values()])
                count += 1
            if not page.get("next_page_token"):
                break
            params["page_token"] = page["next_page_token"]
            time.sleep(pause)  # stay under the request limit
    if count:
        part.replace(out / f"{symbol}.csv")
    else:
        part.unlink()
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--symbols", default=SYMBOLS)
    p.add_argument("--start", default="2019-01-01")
    p.add_argument("--end", default=(date.today() - timedelta(days=2)).isoformat())
    p.add_argument("--feed", default="sip", help="sip = all US exchanges; iex = one exchange")
    p.add_argument("--out", default="data")
    args = p.parse_args()

    key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if not key or not secret:
        raise SystemExit("Set ALPACA_API_KEY and ALPACA_SECRET_KEY first (see README.md).")
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    for symbol in args.symbols.split(","):
        print(f"{symbol}: downloading...", flush=True)
        count = fetch_symbol(symbol, args.start, args.end, args.feed, headers, out)
        print(f"{symbol}: {count:,} bars" if count else f"{symbol}: no data returned")


if __name__ == "__main__":
    main()
