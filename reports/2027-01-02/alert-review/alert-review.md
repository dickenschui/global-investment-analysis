# Alert review · levels 2026-12-25, week to 2027-01-01

9 market conditions, 9 notices (0 duplicates), 6 pushed to Telegram/email. At the official close 8 were verified and 1 refuted. Decisions logged within 7 days: 0 (decision log has 0 entries). System notices: 4.

## By rule

| Rule | Conditions | Notices | Duplicates | Pushed | Verified | Refuted | Unscored | Acted | Verified rate |
|---|---|---|---|---|---|---|---|---|---|
| Extreme daily move | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 100% |
| Large daily move | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 100% |
| Monitor heartbeat gap | 1 | 4 | 3 | 1 | 0 | 0 | 0 | 0 | n/a |
| Revisit trigger crossed | 7 | 7 | 0 | 4 | 6 | 1 | 0 | 0 | 86% |

## Conditions

| Symbol | Rule | Severity | First notice | Notices | Pushed | Quote | Level or prior | Close | Outcome | Usefulness |
|---|---|---|---|---|---|---|---|---|---|---|
| CPER | Extreme daily move | URGENT | 2026-12-31 16:18 | 1 | yes | 35.99 | 32.55 | 35.84 | verified | verified, not acted |
| UNG | Large daily move | WARN | 2026-12-28 18:54 | 1 | yes | 8.9599 | 10.13 | 8.76 | verified | verified, not acted |
| MONITOR | Monitor heartbeat gap | WARN | 2026-12-29 02:19 | 4 | yes |  |  |  | system | system |
| 823 | Revisit trigger crossed | INFO | 2026-12-29 02:19 | 1 | yes | 39.8 | 39.622 | 39.78 | verified | verified, not acted |
| AVGO | Revisit trigger crossed | INFO | 2026-12-28 18:54 | 1 | yes | 400.425 | 369.91025 | 386.85 | verified | verified, not acted |
| BA. | Revisit trigger crossed | INFO | 2026-12-29 09:48 | 1 | no | 21.82 | 20.023375 | 21.75 | verified | verified, not acted |
| C2PU | Revisit trigger crossed | INFO | 2026-12-29 02:19 | 1 | yes | 4.09 | 4.03325 | 4.04 | verified | verified, not acted |
| GSK | Revisit trigger crossed | INFO | 2026-12-29 09:48 | 1 | no | 19.275 | 19.21705 | 19.176 | refuted | noise |
| RR. | Revisit trigger crossed | INFO | 2026-12-29 09:48 | 1 | no | 14.986 | 13.56425 | 14.78 | verified | verified, not acted |
| XLC | Revisit trigger crossed | INFO | 2026-12-28 18:54 | 1 | yes | 117.265 | 110.976 | 113.92 | verified | verified, not acted |

## Coverage gaps, highest priority first

1. **Scheduled checks did not run** (tier 1): 16 of 315 scheduled checks ran. Fix: Start hourly-alerts.yml from an external scheduler (workflow_dispatch); GitHub's own schedule drops most runs on this repository.
2. **Review alerts without headline context** (tier 2): 2 of 2 WARN/URGENT conditions had no matching headline. Fix: Add official feeds or market words for the affected lines (news.MARKET_WORDS).
3. **News feed bls_releases failing** (tier 2): 6 failures in 6 fetches (HTTPError 403: unavailable or not a valid feed). Fix: Fix or replace the feed URL in config/news-sources.json; the reason names the HTTP status.
4. **No official source: mas_media_releases** (tier 3): not configured. Fix: No documented MAS RSS URL was found in the reference app; the reference only links https://www.mas.gov.sg/ and /monetary-policy as pages. Add once the URL is confirmed on mas.gov.sg.
5. **No official source: HKMA_HIBOR** (tier 3): not configured. Fix: Not configured: the HKMA Open API is key-less, but no documentation for the HIBOR endpoint or its field names was available in the reference repo (it only uses the HKMA press-release RSS) and the API documentation site could not be reached from the build container. Confirm the endpoint and fields at apidocs.hkma.gov.hk, add a parser with a fixture, then configure.
6. **No official source: MAS_SORA** (tier 3): not configured. Fix: Not configured: MAS statistics APIs have moved behind an API gateway that issues keys; no documented key-less endpoint was found in the reference repo or reachable official docs.
7. **No official source: SINGSTAT_CPI** (tier 3): not configured. Fix: Not configured: the SingStat Table Builder API is described as public, but the table id and JSON layout for headline CPI could not be confirmed from the reference repo or reachable official docs.
