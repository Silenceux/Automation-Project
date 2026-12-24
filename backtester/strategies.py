"""Three starter strategies, long only.

These are common public ideas written by Claude as hypotheses to test. They are
NOT taken from any video and are NOT known to be profitable. A new strategy is a
class with on_bar(bar) that returns a Signal or None.
"""
from datetime import time

from engine import Signal


class OpeningRangeBreakout:
    """Buy the first close above the 9:30-9:45 high, before noon, on strong volume.
    Stop: range low. Target: 2 x risk."""

    def __init__(self, prior_close):
        self.high, self.low, self.volumes = None, None, []

    def on_bar(self, bar):
        if bar.ts.time() < time(9, 45):
            self.high = bar.high if self.high is None else max(self.high, bar.high)
            self.low = bar.low if self.low is None else min(self.low, bar.low)
            self.volumes.append(bar.volume)
            return None
        if self.high is None or bar.ts.time() >= time(12, 0):
            return None
        if bar.close > self.high and bar.volume > sum(self.volumes) / len(self.volumes):
            return Signal(self.low, None, 2.0)
        return None


class VwapPullback:
    """In a stock holding above VWAP for 15 bars, buy a dip to VWAP that closes
    back above it, 10:00-15:00. Stop: low of last 5 bars. Target: 2 x risk."""

    def __init__(self, prior_close):
        self.value = self.volume = 0.0
        self.above = 0
        self.lows = []

    def on_bar(self, bar):
        self.value += (bar.high + bar.low + bar.close) / 3 * bar.volume
        self.volume += bar.volume
        self.lows = (self.lows + [bar.low])[-5:]
        if not self.volume:
            return None
        vwap = self.value / self.volume
        trending, self.above = self.above >= 15, self.above + 1 if bar.close > vwap else 0
        if time(10, 0) <= bar.ts.time() < time(15, 0) and trending and bar.low <= vwap < bar.close:
            return Signal(min(self.lows) - 0.01, None, 2.0)
        return None


class GapDownReversal:
    """After a 1%-15% gap down, buy a close above the first 5-minute high, before
    11:00. Stop: low of day. Target: yesterday's close.
    Gaps over 15% are skipped: with unadjusted prices a stock split looks like one."""

    def __init__(self, prior_close):
        self.prior = prior_close
        self.gapped = None
        self.first_high = self.low = None

    def on_bar(self, bar):
        if self.gapped is None:
            gap = (bar.open / self.prior - 1) if self.prior else 0.0
            self.gapped = -0.15 <= gap <= -0.01
        self.low = bar.low if self.low is None else min(self.low, bar.low)
        if bar.ts.time() < time(9, 35):
            self.first_high = bar.high if self.first_high is None else max(self.first_high, bar.high)
            return None
        if not self.gapped or self.first_high is None or bar.ts.time() >= time(11, 0):
            return None
        if bar.close > self.first_high:
            return Signal(self.low - 0.01, self.prior, None)
        return None


STRATEGIES = {
    "opening_range_breakout": OpeningRangeBreakout,
    "vwap_pullback": VwapPullback,
    "gap_down_reversal": GapDownReversal,
}
