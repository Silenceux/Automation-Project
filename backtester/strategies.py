"""Long-only strategies. None is known to be profitable.

The first three are common public ideas written by Claude as hypotheses. The
last three are Claude's simplified stock versions of setups taught in videos (see
brain/Trading Brain/Strategies). They leave out the order flow those traders rely
on, and the numbers in them are Claude's, so a result says nothing about the
original methods. A strategy is a class with on_bar(bar) returning Signal or None.
"""
from datetime import time

from engine import Signal
from volume_profile import value_area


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


def overnight_split(prior_bars, bar):
    """A gap over 15% with unadjusted prices may be a split: yesterday's levels are unusable."""
    return abs(bar.open / prior_bars[-1].close - 1) > 0.15


class FabioRangeRetest:
    """9:30-10:00 range and its volume profile. After a close above the range high
    (10:00-12:00), buy a dip to the value area high that holds above the point of
    control and closes back above. Stop: a close below the value area low. Target: 2R."""

    def __init__(self, prior_close):
        self.opening, self.area, self.broke = [], None, False

    def on_bar(self, bar):
        now = bar.ts.time()
        if now < time(10, 0):
            self.opening.append(bar)
            return None
        if self.area is None:
            self.area = value_area(self.opening) or ()
            self.high = max((b.high for b in self.opening), default=None)
        if not self.area:
            return None
        val, poc, vah = self.area
        if not self.broke:
            self.broke = now < time(12, 0) and bar.close > self.high
            return None
        if bar.low < poc:
            self.broke = False  # fell too deep: wait for a new breakout
        elif bar.low <= vah < bar.close:
            return Signal(val, None, 2.0, close_stop=True)
        return None


class CarmineTrappedTraders:
    """Failed break of yesterday's low, 9:35-11:30: heavy volume below it, then a
    close back above within 10 bars. Stop: low of the sweep. Target: the day's high
    before the sweep, if at least 2R away. Break even at 1R, 3 losses end the day."""

    needs_prior_day = True
    max_losses = 3

    def __init__(self, prior_bars):
        self.prior = prior_bars
        self.level = min(b.low for b in prior_bars) if prior_bars else None
        self.volumes, self.index = [], 0
        self.high = self.high_before = self.sweep_low = self.armed_at = None
        self.skip = False

    def on_bar(self, bar):
        if self.level is None:
            return None
        if self.index == 0:
            self.skip = overnight_split(self.prior, bar)
        self.index += 1
        recent, self.volumes = self.volumes, (self.volumes + [bar.volume])[-20:]
        high_so_far, self.high = self.high, bar.high if self.high is None else max(self.high, bar.high)
        if self.skip or bar.ts.time() >= time(11, 30):
            return None
        if bar.low < self.level:
            if self.sweep_low is None:
                self.high_before, self.sweep_low = high_so_far, bar.low
            self.sweep_low = min(self.sweep_low, bar.low)
            heavy = len(recent) >= 5 and bar.volume >= 2 * sum(recent) / len(recent)
            if self.armed_at is None and heavy and bar.ts.time() >= time(9, 35):
                self.armed_at = self.index
        if self.armed_at is not None and self.index - self.armed_at > 10:
            self.armed_at = None
        if bar.close > self.level and self.sweep_low is not None:
            stop, target, armed = self.sweep_low - 0.01, self.high_before, self.armed_at
            if armed is not None:
                self.armed_at = self.sweep_low = None
                if target is not None:
                    return Signal(stop, target, None, breakeven_r=1.0, min_r=2.0)
            elif bar.low >= self.level:
                self.sweep_low = None  # that sweep is over
        return None


class AndreaFailedBreakout:
    """Open inside yesterday's value area. A 5-minute close below it, a 5-minute
    close back inside within 60 minutes, then a dip to the value area low that
    closes above it. Stop: low of the excursion. Target: yesterday's point of control."""

    needs_prior_day = True

    def __init__(self, prior_bars):
        self.prior = prior_bars
        self.area = value_area(prior_bars) if prior_bars else None
        self.state = None  # None, "out" (below), "back" (reclaimed), "dead"
        self.started = False
        self.bucket = self.last = self.low = self.left_at = None

    def _five_minute_close(self, price, minute):
        val = self.area[0]
        if self.state in (None, "back") and price < val:
            self.state, self.left_at = "out", minute
        elif self.state == "out" and price > val:
            self.state = "back" if minute - self.left_at <= 60 else "dead"
        elif self.state is None:
            self.low = None  # only a wick went under: no excursion yet

    def on_bar(self, bar):
        if not self.area:
            return None
        val, poc, vah = self.area
        if not self.started:
            self.started = True
            if overnight_split(self.prior, bar) or not val <= bar.open <= vah:
                self.state = "dead"
        if self.state == "dead":
            return None
        minute = bar.ts.hour * 60 + bar.ts.minute
        bucket = minute // 5
        if self.bucket is not None and bucket != self.bucket and self.last is not None:
            self._five_minute_close(self.last, self.bucket * 5 + 4)  # last minute was missing
        self.bucket, self.last = bucket, bar.close
        # The excursion's low includes every bar from the first one under the level.
        if bar.low < val:
            self.low = bar.low if self.low is None else min(self.low, bar.low)
        retest = self.state == "back" and bar.low <= val < bar.close
        if minute % 5 == 4:
            self._five_minute_close(bar.close, minute)
            self.last = None
        if retest and self.state == "back" and self.low is not None:
            self.state = "dead"
            return Signal(self.low - 0.01, poc, None)
        return None


class ThreeMinutes:
    """Joins 1-minute bars into 3-minute bars counted from 9:30."""

    def __init__(self):
        self.bucket, self.parts = None, []

    def add(self, bar):
        """The 3-minute bars (open, high, low, close, volume) that this bar completes."""
        minute = bar.ts.hour * 60 + bar.ts.minute - (9 * 60 + 30)
        done = []
        if self.parts and minute // 3 != self.bucket:
            done.append(self._close())  # the bucket's last minute was missing
        self.bucket = minute // 3
        self.parts.append(bar)
        if minute % 3 == 2:
            done.append(self._close())
        return done

    def _close(self):
        p, self.parts = self.parts, []
        return (p[0].open, max(b.high for b in p), min(b.low for b in p), p[-1].close,
                sum(b.volume for b in p))


class EmaVwapCross:
    """Austin McConnell's entry on 3-minute bars, shares only: buy when the 9 EMA
    of closes crosses above the session VWAP (of open/high/low/close average).
    The exit and stop are Claude's, as the video gives none: sell when the EMA
    closes back below VWAP, or 0.5% under the signal price. Every cross is taken."""

    needs_prior_day = True
    repeats = True

    def __init__(self, prior_bars):
        self.ema = None
        warm = ThreeMinutes()
        for bar in prior_bars or []:  # the EMA carries over, as on a chart
            for three in warm.add(bar):
                self._update_ema(three[3])
        self.warm = self.ema is not None
        self.bars = ThreeMinutes()
        self.value = self.volume = 0.0
        self.above = None  # was the EMA above VWAP at the last 3-minute close?
        self.exit_now = False

    def _update_ema(self, close):
        self.ema = close if self.ema is None else self.ema + 0.2 * (close - self.ema)

    def on_bar(self, bar):
        signal, self.exit_now = None, False
        for o, h, l, c, v in self.bars.add(bar):
            self._update_ema(c)
            self.value += (o + h + l + c) / 4 * v
            self.volume += v
            if not self.volume:
                continue
            was, self.above = self.above, self.ema > self.value / self.volume
            self.exit_now = not self.above
            if self.warm and was is False and self.above:
                signal = Signal(c * 0.995, float("inf"), None)
        return signal


STRATEGIES = {
    "ema_vwap_cross": EmaVwapCross,
    "opening_range_breakout": OpeningRangeBreakout,
    "vwap_pullback": VwapPullback,
    "gap_down_reversal": GapDownReversal,
    "fabio_range_retest": FabioRangeRetest,
    "carmine_trapped_traders": CarmineTrappedTraders,
    "andrea_failed_breakout": AndreaFailedBreakout,
}
