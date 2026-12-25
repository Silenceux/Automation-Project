Claude's settings for the 1-minute stock versions, not from any video.

- US stocks, long only, regular session, 1-minute bars (5-minute bars built from them)
- $25,000 account, 0.5% risk per trade, at most 4 positions of 25% each, no new trades after a 1.5% losing day
- $0.02 slippage per share each side, flat by 15:55
- Volume profile from bars: put each 1-minute bar's volume at its typical price (high + low + close) / 3, in bins of 0.05% of price. Value area = 70% of volume around the busiest bin. This is rougher than a real profile.
- Daily ATR = 14-day average true range from earlier days only
- 2024 onward is held out. Count every version you try; the more you try, the more likely one looks good by luck.

The backtester runs three: [[Fabio - Opening range breakout retest]] (`fabio_range_retest`), [[Carmine - Trapped traders reversal]] (`carmine_trapped_traders`) and [[Andrea - Failed breakout back into value]] (`andrea_failed_breakout`). The others are not coded; some need daily ATR, which is not built.
