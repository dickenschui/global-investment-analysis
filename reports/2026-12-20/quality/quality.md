#### Data quality 2026-12-20 (vs 2026-12-17)

- **Accuracy:** manifest verified (7 files).
  - identity: all rows on expected venue, currency and type
  - snapshot vs weekly close: no gap over 10% (London x100 for pence)
  - weekly moves over 25% (check before acting): VIX 23.25 -> 17.39 (-25.2%, 2026-12-14)
  - contract ids unchanged
  - SG dividend records changed: D05 +0/-6 removed 20250407 0.6, 20250516 0.15, 20250516 0.6, 20250814 0.15, 20250814 0.6, 20251113 0.75; O39 +0/-3 removed 20250425 0.16, 20250425 0.41, 20250808 0.41; C2PU +0/-4 removed 20250212 0.0061, 20250212 0.0177, 20250813 0.0225, 20250813 0.054
  - options: 11 underlyings, 161 contracts
- **Coverage:** 98/98 instruments with prices (100.0%).
  - missing: none
  - stale (last bar over 10 days old): none

