#### Data quality 2027-01-02 (vs 2026-12-26)

- **Accuracy:** manifest verified (7 files).
  - identity: all rows on expected venue, currency and type
  - snapshot vs weekly close: no gap over 10% (London x100 for pence)
  - no weekly move over 25%
  - week close against the daily record of 2026-12-31: 98 compared, 96 identical, 2 within 0.05% (the feed's price grid), none unconfirmed
  - contract ids unchanged
  - SG dividend records unchanged
  - options: 11 underlyings, 161 contracts
- **Coverage:** 98/98 instruments with prices (100.0%).
  - missing: none
  - stale (last bar over 10 days old): none

