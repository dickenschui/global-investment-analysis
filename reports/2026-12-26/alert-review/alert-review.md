# Alert review · levels 2026-12-18, week to 2026-12-25

0 market conditions, 0 notices (0 duplicates), 0 pushed to Telegram/email. At the official close 0 were verified and 0 refuted. Decisions logged within 7 days: 0 (decision log has 0 entries). System notices: 1.

## By rule

| Rule | Conditions | Notices | Duplicates | Pushed | Verified | Refuted | Unscored | Acted | Verified rate |
|---|---|---|---|---|---|---|---|---|---|
| Monitor heartbeat gap | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | n/a |

## Conditions

| Symbol | Rule | Severity | First notice | Notices | Pushed | Quote | Level or prior | Close | Outcome | Usefulness |
|---|---|---|---|---|---|---|---|---|---|---|
| MONITOR | Monitor heartbeat gap | WARN | 2026-12-25 07:36 | 1 | yes |  |  |  | system | system |

## Coverage gaps, highest priority first

1. **Weekly levels stale** (tier 1): 1 checks after the week end still used these levels. Fix: Run the weekly refresh (the routine needs the repository attached) and merge its PR.
2. **Scheduled checks did not run** (tier 1): 7 of 315 scheduled checks ran. Fix: Start hourly-alerts.yml from an external scheduler (workflow_dispatch); GitHub's own schedule drops most runs on this repository.
3. **News feed bls_releases failing** (tier 2): 1 failures in 1 fetches (HTTPError 403: unavailable or not a valid feed). Fix: Fix or replace the feed URL in config/news-sources.json; the reason names the HTTP status.
4. **No official source: mas_media_releases** (tier 3): not configured. Fix: No documented MAS RSS URL was found in the reference app; the reference only links https://www.mas.gov.sg/ and /monetary-policy as pages. Add once the URL is confirmed on mas.gov.sg.
5. **No official source: HKMA_HIBOR** (tier 3): not configured. Fix: Not configured: the HKMA Open API is key-less, but no documentation for the HIBOR endpoint or its field names was available in the reference repo (it only uses the HKMA press-release RSS) and the API documentation site could not be reached from the build container. Confirm the endpoint and fields at apidocs.hkma.gov.hk, add a parser with a fixture, then configure.
6. **No official source: MAS_SORA** (tier 3): not configured. Fix: Not configured: MAS statistics APIs have moved behind an API gateway that issues keys; no documented key-less endpoint was found in the reference repo or reachable official docs.
7. **No official source: SINGSTAT_CPI** (tier 3): not configured. Fix: Not configured: the SingStat Table Builder API is described as public, but the table id and JSON layout for headline CPI could not be confirmed from the reference repo or reachable official docs.
