# Alert review · levels 2026-12-11, week to 2026-12-18

15 market conditions, 15 notices (0 duplicates), 15 pushed to Telegram/email. At the official close 14 were verified and 1 refuted. Decisions logged within 7 days: 0 (decision log has 0 entries). System notices: 1.

## By rule

| Rule | Conditions | Notices | Duplicates | Pushed | Verified | Refuted | Unscored | Acted | Verified rate |
|---|---|---|---|---|---|---|---|---|---|
| Large daily move | 4 | 4 | 0 | 4 | 3 | 1 | 0 | 0 | 75% |
| Monitor heartbeat gap | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | n/a |
| Option idea moving against | 3 | 3 | 0 | 3 | 3 | 0 | 0 | 0 | 100% |
| Revisit trigger crossed | 8 | 8 | 0 | 8 | 8 | 0 | 0 | 0 | 100% |

## Conditions

| Symbol | Rule | Severity | First notice | Notices | Pushed | Quote | Level or prior | Close | Outcome | Usefulness |
|---|---|---|---|---|---|---|---|---|---|---|
| EUR.GBP | Large daily move | WARN | 2026-12-17 14:30 | 1 | yes | 0.84001 | 0.8358 | 0.8353 | refuted | noise |
| NVDA | Large daily move | WARN | 2026-12-17 19:23 | 1 | yes | 137.6201 | 123.28 | 141.22 | verified | verified, not acted |
| QQQ | Large daily move | WARN | 2026-12-17 19:23 | 1 | yes | 663.97 | 638.94 | 677.9 | verified | verified, not acted |
| SPY | Large daily move | WARN | 2026-12-17 19:23 | 1 | yes | 716.61 | 696.15 | 727.39 | verified | verified, not acted |
| MONITOR | Monitor heartbeat gap | WARN | 2026-12-18 06:28 | 1 | yes |  |  |  | system | system |
| GOOGL | Option idea moving against | WARN | 2026-12-17 19:23 | 1 | yes | 279.78 | 279.3 | 282.49 | verified | verified, not acted |
| NVDA | Option idea moving against | WARN | 2026-12-17 14:30 | 1 | yes | 130.79 | 129.444 | 141.22 | verified | verified, not acted |
| QQQ | Option idea moving against | WARN | 2026-12-18 18:16 | 1 | yes | 675.02 | 670.887 | 677.9 | verified | verified, not acted |
| AMZN | Revisit trigger crossed | INFO | 2026-12-17 14:30 | 1 | yes | 254.89 | 253.459 | 264.38 | verified | verified, not acted |
| AVGO | Revisit trigger crossed | INFO | 2026-12-17 14:30 | 1 | yes | 368.46 | 365.99125 | 391.05 | verified | verified, not acted |
| CRWD | Revisit trigger crossed | INFO | 2026-12-17 19:23 | 1 | yes | 240.82 | 239.929 | 255.14 | verified | verified, not acted |
| IGV | Revisit trigger crossed | INFO | 2026-12-18 18:16 | 1 | yes | 103.68 | 101.916 | 104.43 | verified | verified, not acted |
| RR. | Revisit trigger crossed | INFO | 2026-12-17 14:30 | 1 | yes | 14.044 | 13.424 | 14.304 | verified | verified, not acted |
| XLC | Revisit trigger crossed | INFO | 2026-12-17 19:23 | 1 | yes | 111.14 | 110.8425 | 113.99 | verified | verified, not acted |
| XLRE | Revisit trigger crossed | INFO | 2026-12-17 19:23 | 1 | yes | 44.13 | 43.6325 | 44.3 | verified | verified, not acted |
| XLY | Revisit trigger crossed | INFO | 2026-12-18 18:16 | 1 | yes | 117.775 | 115.9 | 117.67 | verified | verified, not acted |

## Coverage gaps, highest priority first

1. **Scheduled checks did not run** (tier 1): 7 of 315 scheduled checks ran. Fix: Start hourly-alerts.yml from an external scheduler (workflow_dispatch); GitHub's own schedule drops most runs on this repository.
2. **No vendor quote for KWEB** (tier 1): missing in 7 of 7 checks. Fix: Check the Yahoo ticker in config/universe.json for this line.
3. **News feed bls_releases failing** (tier 2): 4 failures in 4 fetches (HTTPError 403: unavailable or not a valid feed). Fix: Fix or replace the feed URL in config/news-sources.json; the reason names the HTTP status.
4. **No official source: mas_media_releases** (tier 3): not configured. Fix: No documented MAS RSS URL was found in the reference app; the reference only links https://www.mas.gov.sg/ and /monetary-policy as pages. Add once the URL is confirmed on mas.gov.sg.
5. **No official source: HKMA_HIBOR** (tier 3): not configured. Fix: Not configured: the HKMA Open API is key-less, but no documentation for the HIBOR endpoint or its field names was available in the reference repo (it only uses the HKMA press-release RSS) and the API documentation site could not be reached from the build container. Confirm the endpoint and fields at apidocs.hkma.gov.hk, add a parser with a fixture, then configure.
6. **No official source: MAS_SORA** (tier 3): not configured. Fix: Not configured: MAS statistics APIs have moved behind an API gateway that issues keys; no documented key-less endpoint was found in the reference repo or reachable official docs.
7. **No official source: SINGSTAT_CPI** (tier 3): not configured. Fix: Not configured: the SingStat Table Builder API is described as public, but the table id and JSON layout for headline CPI could not be confirmed from the reference repo or reachable official docs.
