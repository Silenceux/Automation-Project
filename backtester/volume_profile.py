"""A rough volume profile from 1-minute bars.

Each bar's volume is placed at its typical price, in bins of 0.05% of price.
Real profiles use every trade, so treat these levels as approximations.
"""

BIN = 0.0005


def value_area(bars, share=0.70):
    """Return (value area low, point of control, value area high), or None."""
    traded = [b for b in bars if b.volume > 0]
    if not traded:
        return None
    width = (traded[0].high + traded[0].low + traded[0].close) / 3 * BIN
    volumes = {}
    for b in traded:
        i = int((b.high + b.low + b.close) / 3 // width)
        volumes[i] = volumes.get(i, 0) + b.volume
    poc = max(volumes, key=volumes.get)
    low = high = poc
    inside, goal = volumes[poc], sum(volumes.values()) * share
    bottom, top = min(volumes), max(volumes)
    while inside < goal:
        above = volumes.get(high + 1, 0) if high < top else -1
        below = volumes.get(low - 1, 0) if low > bottom else -1
        if above >= below:
            high += 1
            inside += above
        else:
            low -= 1
            inside += below
    return low * width, (poc + 0.5) * width, (high + 1) * width
