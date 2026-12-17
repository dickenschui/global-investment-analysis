#### Data quality 2026-12-17 (vs 2026-10-11)

- **Accuracy:** manifest verified (7 files).
  - identity: all rows on expected venue, currency and type
  - snapshot vs weekly close: no gap over 10% (London x100 for pence)
  - no weekly move over 25%
  - contract ids unchanged
  - SG dividend records changed: D05 +6/-0 (20250407 0.6, 20250516 0.15, 20250516 0.6, 20250814 0.15, 20250814 0.6, 20261113 0.81); O39 +3/-0 (20250425 0.16, 20250425 0.41, 20250808 0.41); Z74 +1/-1 (20261130 0.09) removed 20251120 0.082; CJLU +1/-1 (20261112 0.0274) removed 20251114 0.0271; J69U +1/-2 (20261029 0.06214) removed 20251031 0.0017, 20251031 0.05793; ME8U +2/-2 (20261103 0.0045, 20261103 0.0252) removed 20251105 0.0061, 20251105 0.0257; M44U +2/-2 (20261104 0.00791, 20261104 0.01025) removed 20251104 0.00637, 20251104 0.01178; N2IU +2/-2 (20261106 0.0002, 20261106 0.0192) removed 20251029 0.0003, 20251029 0.0198; C2PU +4/-0 (20250212 0.0061, 20250212 0.0177, 20250813 0.0225, 20250813 0.054); S63 +1/-1 (20261123 0.05) removed 20251121 0.04
  - options: 11 underlyings, 165 contracts
- **Coverage:** 98/98 instruments with prices (100.0%).
  - missing: none
  - stale (last bar over 10 days old): none

