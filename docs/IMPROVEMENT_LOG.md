# Improvement Log

The system must get better every week. Each weekly run answers the self-review questions
below, appends an entry here and ships **one** improvement (code, data or rule) in its pull request.

## Input scorecard

| Input | Status | Why it matters | Source to fix it | Priority |
|---|---|---|---|---|
| Weekly prices, 96 instruments, 5 markets | **Have** (IBKR) | Trend, momentum, risk | IBKR connector | — |
| Option chains, IV and greeks | **Have** (IBKR, 11 underlyings) | Options sleeve | IBKR connector | — |
| SG distributions | **Added 2026-10-11**: 4–5 years per name from IBKR corporate actions (`data/history/sg_distributions_5y.json`) | Sustainable yield and payout record | Refresh quarterly with the same call | — |
| Earnings dates | **Missing** | An option held through earnings carries a hidden volatility event | Bigdata.com corporate calendar (needs credit) | **Critical** for options |
| Macro calendar (CPI, payrolls, central banks) | **Missing** | Hourly alerts should know when a release is due | Bigdata.com economic calendar (needs credit) | High |
| Fundamentals: valuation, margins, FCF, estimates | **Missing** | Trend calls can hide stretched valuations | Financial Datasets (needs credit) or company filings | High |
| Interest rates and curve (2y/10y, policy rates) | **Added 2026-10-11**: 3m, 5y, 10y, 30y Treasury yields and VIX3M from IBKR (weekly since 2009); monitor reads curve shape, term premium and volatility term structure. 2-year and policy rates still missing | Rates drive REITs, growth and FX | FRED/ECB/BoE via GitHub Actions (`macro-daily.yml`) | Medium |
| Credit spreads | **Added 2026-10-11** (HYG vs LQD reading and tilt) | Early warning of risk-off | IBKR | — |
| Breadth beyond the monitored names | **Partial** | 9–15 names per market is a thin breadth sample | Add equal-weight ETFs (RSP) and advance/decline via IBKR | Medium |
| News and sentiment | **Missing** | Explains exceptions in hourly alerts | Bigdata.com search/sentiment (needs credit) | Medium |
| Positioning: short interest, futures positioning (COT), put/call ratios | **Missing** | Crowding risk | IBKR option volumes; CFTC (blocked) | Low |
| Longer price history | **Full universe 2026-10-11**: all 98 instruments, up to 1,000 weekly bars each, plus the 13-week T-bill (IRX). **Extended every week from 2026-12-20** (`extend-history`) | Backtest through 2008, 2011, 2018, 2020 and 2022 | IBKR `step_count` weekly bars | — |
| Total return (dividends in) | **Missing** for equities | Understates income names | IBKR corporate actions for all stocks | Medium |
| Live and delayed quotes | **Delayed / frozen at weekends** | Option prices must be re-checked live | IBKR market-data subscription | Note only |

## Weekly self-review questions

1. **Accuracy:** did any price, yield or option mid fail a cross-check (snapshot vs weekly close, Black-Scholes vs mid, vendor yield vs computed)?
2. **Calls vs outcomes:** in `global-research review`, which calls worked or failed, and did a rule misfire more than twice?
3. **Blind spots and alert value:** which exception or market move did the system miss? Run `global-research alert-review` on last week's alerts (first `git fetch origin alert-state && git checkout origin/alert-state -- reports/<last week>/alerts`): how many alerts were verified at the close, how many were acted on (`config/decision-log.csv` plus the app's `journal` collection), how many were duplicates, and which coverage gap ranks first?
4. **Concentration:** is the Accumulate list over 30% in one sector or one driver (oil, AI capex, rates)?
5. **Options:** did any idea span an earnings date, or have quotes too wide to trade?
6. **Coverage:** which instruments had no data or stale data, and why?
7. **Improvement:** what is the single highest-value improvement for next week, taken from the scorecard?

## Entries

### 2026-10-11 (initial build)
- **Accuracy:** 96/96 instruments collected. Snapshot prices are within 10% of weekly closes (London ×100 for pence). Option mids are within a few percent of Black-Scholes. Singapore yields reconcile to the 9 Oct Codex session.
- **Defects fixed:** misaligned weekly stamps between FX and ETFs (Monday vs Tuesday holidays); a 2-year history for SLV; 1-year returns on 52-bar series; long options ranked on tail moves.
- **Blind spots:** no earnings dates, macro calendar or fundamentals; Bigdata.com and Financial Datasets both report zero credit.
- **Next improvement:** fetch 5-year weekly history and backtest the Accumulate/Avoid rules before trusting them further.

### 2026-10-11 (backtest added)
- **Shipped:** 5-year weekly history for 36 instruments (IBKR), with the last 52 weeks matching the weekly snapshots exactly; walk-forward backtest and Rule Evidence page; HYG/LQD credit reading.
- **Finding:** the trend rules did not work in Oct 2022 – Oct 2026. Accumulate calls lagged the average instrument by 0.6% over 13 weeks and Avoid calls led it by 1.6%. The rule strategy returned 9.9% a year against 18.0% for always-invested equal weight, with a deeper drawdown (−16.3% vs −9.0%). Up-trend signals helped in only 6 of 36 instruments.
- **Alternatives:** a contrarian rule (price below its 40-week average) helped in 32 of 36 instruments and halved drawdown, but beat equal weight only in the first half. No rule beats equal weight in both halves, so none is adopted.
- **Action taken:** rule confidence is shown as LOW on the Desk, Brief and digests: use exit levels for risk control, keep a diversified core, and size new positions at half the Max size.
- **Open question for the owner:** switch the Accumulate rule to a pullback or contrarian entry? That is not done automatically, because four years of mostly rising markets favour mean reversion and could reverse.
- **Next improvement:** extend the history to ten years so it covers a trending bear market (2008-style or 2022), then re-test.

### 2026-10-11 (19-year re-test)
- **Shipped:** 19-year weekly history for the same 36 instruments (IBKR, `data/history/weekly_long`). Every one of the 261 overlapping weeks per instrument matches the 5-year file exactly. Test window starts January 2007 (before that only 6–8 instruments have data); results run 2008-01-04 to 2026-10-09. One bad print removed in the test only (RIO 2007-06-08 at 0.35 between 36.84 and 39.16); raw file kept as returned.
- **Current rule:** fails. Following the calls returned 5.8% a year against 8.7% for equal weight (Sharpe 0.47 vs 0.63), lost in both halves and two of three thirds; active-return t −0.92. It did cut the worst fall (−36% vs −46.5%), which is why exit levels stay as risk control.
- **Alternatives:** contrarian, the 5-year favourite, fails over 19 years (0 of 3 thirds, worst fall −48%), which confirms why it was not adopted last time. The pullback rule (12.1% a year, Sharpe 0.78) passes the halves test but loses 2014–2020, holds a median of 4 names, sits entirely in cash for 109 weeks and has active t 0.98. The long-trend filter "passes" the first half by 0.003 of Sharpe and has active t −0.17.
- **Rule tightened (not loosened):** a rule is adopted only if it beats equal weight on Sharpe in both halves AND all three thirds AND has active t ≥ 2 (`backtest.ADOPTION_T`). MEDIUM confidence now also requires the rule portfolio to beat equal weight risk-adjusted; good cross-sectional ranking alone (+0.2% vs −0.1% per 13 weeks) is not enough. No rule passes, so the live rule is unchanged and confidence stays LOW.
- **Gap fixed:** the weekly routine never re-ran the backtest, so the confidence note would have disappeared from next week's pack. The routine now runs `backtest` before `monitor`.
- **Next improvement:** the rules use price trend only and none beats equal weight. The highest-value next input is fundamentals or valuation (Financial Datasets credit), tested on the same walk-forward basis, plus a cash yield so time in cash is not scored at 0%.

### 2026-10-11 (revalidation and blind-spot fixes)
Two independent reviews: a code and methodology audit of this repo, and a comparison with the ChatGPT/Codex app (`dickenschui/global-investment`, global-investment.streamlit.app).
- **Proven bugs fixed (each with a test):**
  - Hourly alerts compared London quotes in pence with exit levels in pounds, so UK exits could never fire and 12 UK names raised false "revisit" alerts every hour. Quotes are now put in the units of the weekly levels.
  - BA., RR. and NG. were treated as FX pairs; FX now comes from the universe.
  - Frozen quotes are set aside as stale.
  - The live trend used a 41-week average while every document and the backtest used 40; live and backtest calls now agree on 99.8% of 24,292 weekly calls (98.8% before).
  - The 5% options sleeve was not enforced (16 ideas = 15% of the portfolio); now one idea per underlying, within the cap (4.75% this week).
  - The "significant" flag ignored the sign of t.
  - Data gaps were booked as one-week returns.
  - The Brief and Telegram ignored the risk budget.
  - The UK page mislabelled pounds as pence.
  - The app ignored the risk budget.
  - REIT distribution components on one ex-date are one payment.
- **Data:**
  - Long history now covers all 98 instruments; every overlapping week matches this week's snapshots exactly.
  - Four 2007 London unit errors are dropped automatically. Permanent pence/pound level breaks drop earlier history, and the default start is 2007.
  - The Rolls-Royce October 2020 rights-issue window is excluded as a documented exception.
- **Model blind spots fixed:**
  - The backtest now also simulates the Desk as it is run: risk-sized buys on Accumulate, hold to the exit, T-bill cash, 10 bp costs. It is compared with the same exposure spread over everything, at the signal close and a week later, at full and half size.
  - Exits closed a mean 2.3% beyond the level over 662 exits, so sizing now adds a 2% gap allowance.
  - The SG income screen uses the lower of the 12-month and four-year-average yields; AJBU leaves the band (6.21% to 4.97%).
  - Option ideas carry an earnings note and never an invented date. The paid calendars still have no credit.
  - A portfolio check reports correlated clusters, gross exposure, risk to exits and true volatility.
  - The base currency is now GBP from the owner's confirmed mandate (`config/investor.json`), and the FX advice was rewritten for it.
- **Findings (83 rated instruments, 2008–2026):**

  | Version | Return a year | Sharpe | Worst fall |
  |---|---|---|---|
  | Desk, full size | 7.3% | 0.62 | −21.4% |
  | Same exposure, no selection | 7.4% | 0.63 | −22.2% |
  | Desk, trading a week later | 7.2% | 0.59 | −26.5% |
  | Desk, half size | 5.9% | 0.67 | −15.7% |
  | Always-invested equal weight | 9.9% | 0.69 | −43.9% |

  - The exits cut the 2008-style drawdown roughly in half; name selection adds nothing.
  - At full size the worst fall breaches the owner's 20% tolerance; half size fits it.
- **Tested and rejected:** capping correlated clusters at 1% risk lowered the Sharpe ratio in both halves (0.57 vs 0.62), so the check reports clusters but does not cut sizes. No entry variant passes the adoption test, so confidence stays LOW.
- **From the ChatGPT app, adopted:** GBP-primary mandate and drawdown tolerance; stale-quote gating.
- **From the ChatGPT app, still to adopt:**
  - A delivery path that does not depend on Claude connectors: its GitHub Actions email already works, while our routines still have no connectors attached.
  - Hash manifests for snapshot files.
  - Primary-source RSS headline context for urgent alerts.
  - A whole-portfolio stress test calibrated from our 19-year history.
- **Next improvement:** attach the connectors (owner), then add a SHA-256 manifest written at collection time and checked when loading.


### 2026-10-11 (ChatGPT app improvements adopted; new data sources)
- **Adopted from the ChatGPT app, rebuilt and tested here:**
  - Delivery without Claude connectors: `hourly-alerts.yml` (Yahoo pulse, Gmail SMTP, optional Telegram) and `macro-daily.yml` on GitHub Actions.
  - Condition-state alerting: a notice goes out when a condition first appears or worsens, re-arms only when a fresh quote shows it has cleared, and stays pending until a channel confirms delivery. A 90-minute freshness gate and a heartbeat warning cover the monitor's own gaps (not overnight or weekends).
  - SHA-256 manifests: the loader now refuses a snapshot whose files changed after collection. Contract identity checks and a weekly quality review feed questions 1 and 6 of this log.
  - Primary-source headlines (Fed, BLS, BEA, BoE, ECB and others) attached to URGENT alerts as context, with XML entity declarations refused.
  - Whole-portfolio stress test from our own 19-year history in GBP (see below), and an option-chain check plus exact payoff cross-check before an idea is shown.
  - Journal: a required invalidation condition, Open/Closed status, and every revision kept.
- **Fixed rather than copied:** their Treasury URL typo, a shared concurrency group across workflows, checks written as string literals, and use of unadjusted closes. Our heartbeat counts only missed scheduled runs, so overnight and weekend breaks are not reported as outages.
- **New data:**
  - IBKR CBOE indices for 5, 10 and 30-year Treasury yields and VIX3M (weekly since 2009). The monitor now reads curve shape (10y−3m +1.19 pts, steepening), term premium (30y−5y +0.58 pts) and volatility term structure (VIX/VIX3M 0.84, contango).
  - 30 official series configured (FRED rates, spreads, inflation, claims and financial conditions; ECB FX; Bank Rate; ONS CPI and CPIH; Treasury par curve; World Bank GDP). These are fetched on GitHub Actions because they are blocked here. All are `verified: false` until the first run.
- **Stress test this week (Accumulate+Hold at max size, 74.2% gross, GBP):**

  | Episode | Full size | Half size | Verdict |
  |---|---|---|---|
  | GFC | −17.6% | −8.8% | none: 13% of the book had no history |
  | Euro crisis | −4.4% | −2.2% | none: same gap |
  | China/oil | −4.8% | −2.4% | within 20% |
  | Covid crash | −14.0% | −7.0% | within 20% |
  | 2022 rates shock | −1.5% | −0.7% | within 20% |

  The SG income sleeve lost 18–25% of capital in GBP in the China/oil and Covid windows. With a 20% payout cut, its income fell 14–18%. A stronger SGD cushioned 2022.
- **Chain check:** 154 contracts were checked and 1 issue found (FXI 2027-01-15 31P: an ask with no bid). No idea used it.
- **First live runs on GitHub Actions (same day):**
  - **Macro:** 27 of 30 official series fetched and parsed: FRED, ECB, Bank of England, ONS, the Treasury par curve and World Bank China and US. These are now `verified: true`.
  - **World Bank:** Singapore, Hong Kong and UK GDP timed out on the first run. With one retry, the second run fetched all 30 of 30 series, and every source is now verified.
  - **Cross-check:** the Treasury par curve agrees with the IBKR indices (10y 5.24% vs 5.244%, 30y 5.60% vs 5.600%). The 3-month rates differ by basis: the IBKR T-bill discount rate is 4.06%, FRED constant maturity 4.23%. The curve reading now names its basis.
  - **Yahoo:** 69 of 69 quotes returned. On a Sunday all were correctly set aside as stale, so nothing fired. State is kept on the `alert-state` branch. Email was skipped until the mail secrets are added.
  - **New official readings:**
    - US high-yield spread tight at 3.15 pp but widening (+0.45 over 3 months).
    - US CPI 3.4% y/y (Aug).
    - UK Bank Rate 3.75% with CPIH 3.3%, so the real rate is +0.45 pp.
    - Jobless claims falling 9.7% over 13 weeks.
    - Chicago Fed financial conditions looser than average.
  - The monitor never reads an official observation dated after the snapshot week.
- **Limits:**
  - News feeds have not run live yet: they are fetched only when an URGENT alert fires.
  - HKMA, MAS and SingStat are not configured; the endpoints were not confirmed or need keys.
  - Stress returns are price-only weekly closes with weights held fixed.
- **Next improvement:** merge, add the mail secrets, run both workflows by hand, and set `verified: true` source by source from the run log.

### 2026-10-18 (alert value, duplicates, provenance and coverage)

- **Measured** (`reports/2026-10-11/alert-review/`, levels of 9 October, week to 16 October; closes from IBKR):
  - 25 of 315 scheduled checks ran (8%). Yahoo returned every quote it was asked for (69 of 69 when markets were
    open); the long "No live quote" lists were closed markets, not data gaps.
  - 13 market conditions produced 15 notices: 2 duplicates (LSEG and ISF crossed their revisit levels, fell back and
    were re-sent later in the week). The heartbeat gap was sent twice on 12 October.
  - At the Friday close 9 of 13 were verified and 4 refuted. Revisit triggers: 6 of 9 verified (LSEG, ISF, SSE, 857,
    000333, 823); DBA, UNG and U11 fell back. One-day moves: TLT, XLV and the VIX spike held; USD/SGD fully reversed.
  - Only 5 market alerts were pushed (3 verified). The 8 INFO revisit alerts were logged but never pushed, by design,
    and 6 of them were verified. Nothing was acted on: the decision log is empty, and the weekly refresh that would
    act on confirmed revisit levels did not run on 17 October (the routine still has no repository attached).
  - No alert carried a headline: context was attached to URGENT alerts only, and none fired. The BLS feed failed 11 of
    11 fetches; the reason did not record the HTTP status.
- **Shipped:**
  - `global-research alert-review`: verifies each alert at the official close, counts duplicates, pushes and
    decisions logged, and ranks coverage gaps.
  - Repeats within the desk week (one-day moves: the same day) are logged, not re-sent; a higher severity still is.
  - One message per run: each symbol once, grouped by what to do, monitor notices apart, closed markets counted not
    listed. Prices are labelled as delayed vendor quotes and headlines as unverified keyword matches.
  - Headline context now goes on WARN alerts too. News failures record the HTTP status.
  - Run records hold `pushed`, `repeats`, `no_quote`, `not_live` and each alert's quote and reference, so next week's
    one-day moves are scored automatically.
  - A "Weekly levels stale" monitor notice fires once levels are more than 9 days old.
- **Coverage gaps, in priority order:**
  1. Checks that did not run (92% of slots). Fix: external scheduler calling workflow_dispatch (owner action).
  2. Weekly refresh not running, so from 19 October every level is a week old. Fix: attach the repository to the
     routine (owner action).
  3. No headline context on review alerts. Fixed in code; measure again next week.
  4. BLS feed. Next week's runs will name the HTTP status; then fix or replace it.
  5. No official source for MAS, SORA, HIBOR or SingStat CPI.
- **Limits:** "acted" is measured from `config/decision-log.csv`. The app's journal is a shared store on the Desk
  artifact (read with ArtifactData, collection `journal`); it was also empty on 18 October, so the count of 0 stands.
  Journal entries should be counted as decisions in question 3. The one-day moves above were reconciled by hand from
  the rounded % in the alert text.

### 2026-12-17 (first refresh since 11 October; run mid-week on the owner's request)

Levels had been 69 days old. This run was started on a Thursday, so the levels are dated to the last completed week
(Friday 11 December). The Saturday run on 19 December will add the week to 18 December.

- **1. Accuracy.**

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

  Cross-checks beyond the quality command:
  - Against the 11 October snapshot, every overlapping weekly bar is identical except SOXX (all 42 bars at one third:
    the 3-for-1 split of 5 November, already in `config/splits.json`) and last-digit revisions by IBKR on five London
    names (BA. 12 bars, ULVR 4, LLOY 2, HSBA 1, SSE 1). BA. was fetched a second time directly and matched the saved
    bars.
  - Against the daily closes on file, 440 weeks were compared and 13 differ: SOXX 3 (split); 9988 2, BA. 2 and SHEL 1
    by 0.02 or less; and five A-shares for the week to 16 October. On those five the weekly bar is right and
    `data/daily/2026-10-16.json` is wrong: IBKR's daily history now shows 600519 closing at 1324.97 on 16 October,
    while the file holds 1329, a print taken before the Shanghai close. Today's Asia file was checked the same way and
    matches (600519 1512).
  - Rates: the 11 overlapping weekly bars of IRX, FVX, TNX, TYX and VIX3M matched exactly; 9 bars were appended.
  - Older SG dividend records (2025) now come back from IBKR for D05, O39 and C2PU. The yield uses the last 365 days
    only, so they do not change it.
  - Options: bid is at or below ask on all 165 contracts and the chain check found 0 issues. Model value against the
    quoted mid on the five ideas shown: within 2% on the two single puts and 7–17% on the three spreads, where the
    far leg carries a higher implied volatility than the near leg.
- **2. Calls vs outcomes.** The decision log is empty, so `review` has nothing to score. The 9 October calls were
  scored against the 11 December closes instead (83 rated instruments, price only, SOXX split-adjusted):

  | 9 October stance | Names | Mean return to 11 December |
  |---|---|---|
  | Accumulate | 12 | −15.0% |
  | Hold | 13 | −6.6% |
  | Watch | 26 | −3.3% |
  | Avoid | 32 | −5.0% |
  | All | 83 | −6.2% |

  The Accumulate rule misfired on 7 of 12 names: NVDA −44.4%, SOXX −28.3%, GOOGL −23.5%, XLK −21.5%, CPER −19.4%,
  QQQ −14.7% and SPY −9.4% all had a weekly close below their exit level. Two Hold names did too (META, NOW). Only
  AAPL (+0.6%) and XLV (+5.1%) rose. This is one nine-week sample; it agrees with the 19-year result that the calls do
  not forecast returns, and confidence stays LOW. The live rule is unchanged: the backtest reproduced last time's
  result exactly, and no variant passes the adoption test.
- **3. Blind spots and alert value.** `reports/2026-12-17/alert-review/` (levels of 9 October):
  - The first week is as reported on 18 October: 13 conditions, 15 notices, 2 duplicates, 0 acted on.
  - After 16 October another 130 checks ran against the same levels. "Weekly levels stale" was sent 48 times and
    was right every time. The first-ranked coverage gap is that the weekly refresh did not run for nine weeks; it now
    runs in a session that has the repository and the connectors.
  - Exit-level notices were sent for ten names: GOOGL 22 October, NOW 29 October, META, NVDA and SOXX 5 November,
    CPER 16 November, QQQ and XLK 17 November, SPY 20 November, XOM 16 December. Nine were real. SOXX was false: the
    quote of 135.12 was post-split and the level of 455.48 pre-split. That is fixed (levels are split-adjusted from
    the split date). XOM traded at 146.43 against a 146.82 exit and closed at 146.90.
  - Nothing was acted on: `config/decision-log.csv` and the app's `journal` collection are both empty.
  - Option ideas were dropped without a word for NVDA, GOOGL and QQQ: the desk had turned Avoid on them, the chain
    held calls only, and the ideas code skipped a name with no contract of the needed right silently. Fixed below.
- **4. Concentration.** Two names are rated Accumulate, both London-listed: LSEG (market infrastructure, max 1.7%) and
  SSE (utilities, max 3.0%), after the 75% risk budget. SSE and NG. form one correlated cluster. Accumulate plus Hold
  at max size is 45.3% gross. The options sleeve is one-sided: all five ideas are bearish and three of them (QQQ,
  NVDA, GOOGL) share the US-technology driver, 2.8% of the portfolio in premium out of 4.75% used.
- **5. Options.** Results dates are not verified for NVDA and GOOGL (no calendar credit), so treat both as spanning a
  report. Too wide to trade and not shown: both ORCL structures, both FXI structures, the KWEB spread and the GOOGL
  spread. Every option quote is frozen from the 16 December session; re-price before trading. 47 of 165 contracts
  came back without greeks; the ideas do not use them.
- **6. Coverage.** 98 of 98 instruments, none stale. NOW returned two years of bars; the A-shares 52. `prior_close`
  was empty for 9 of 11 option underlyings. KWEB lists one regular expiry near the target. Macro: 30 of 30 official
  series fetched on 16 December, none carried forward; HKMA HIBOR, MAS SORA and SingStat CPI are still not
  configured. News: the BLS feed still fails (HTTP 403 on the 17 December run).
- **Shipped this week (the one improvement): an unfinished week is no longer a weekly close.** A collection made
  before Friday's New York close returns a bar for the week still trading. The loader now leaves out any bar whose
  week had not finished when its file was retrieved, and names it in the instrument's `unfinished_week`
  (`data.last_finished_week`, `tests/test_unfinished_week.py`). Without this, today's levels would have been dated
  Friday 18 December, a day that has not happened, on Thursday-morning prices.
- **Defects fixed, each with a test:**
  - An underlying whose chain lacks the right the desk now needs is listed under "skipped" with the reason.
  - Time to expiry runs from the option file's `quote_date` when it names one. Today the levels are as of 11 December
    and the quotes are from 16 December; counting from the levels date gave 70 days where 65 remain.
  - `docs/OPTIONS_COLLECTION.md`: which right to collect follows the current stance, not a fixed list, and the
    underlying price must come from the same session as the quotes. Today the first pass paired Thursday pre-market
    prints (NVDA 129.53) with Wednesday option quotes (NVDA closed at 123.28); the file now stores the 16 December
    close as `last` and keeps the print as `premarket_last`. Puts for NVDA, GOOGL and QQQ were collected in a second
    pass.
- **Since the last entry, merged in pull requests 7 to 9:** a 13F holdings skill (needs a local fetch: the SEC blocks
  cloud addresses); split-adjusted levels from the split date; a `daily-file` command that picks each session's bar
  by date and counts a null or zero close as missing; evidence-backed release of closes held back "to check".
- **7. Next improvement.** `data/history/weekly_long` holds prices to 9 October for everything except rates, so the
  backtest window and the stress test's FX rate (`rate_date` 2026-10-09) are nine weeks behind. Append each week's
  completed bars to the long history at collection time, with the same overlap check the rates file uses. Second:
  `daily-file` should refuse a bar whose session has not closed, which is how the 16 October A-share prints got in.

### 2026-12-20 (week to 18 December; the long history now moves with the weekly data)

The Saturday run was delivered to this session while it was not running and started on Sunday evening, about 36
hours late. Collected on a weekend, so every bar is a finished week and the levels are as of Friday 18 December.

- **1. Accuracy.**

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

  Cross-checks beyond the quality command:
  - The VIX move is real: the quote snapshot shows 17.39 too, after a week in which SPY rose 3.1%.
  - Against the 17 December snapshot every shared finished week is identical, except 15 last-digit restatements on
    BA. (17.115 back to 17.116, the value stored in October).
  - Against the daily closes on file, 440 weeks compared and 12 differ, all known: SOXX 3 (pre-split daily files),
    9988 2, BA. 1 and SHEL 1 by 0.02 or less, and the five A-share prints of 16 October. There is no daily file for 17
    or 18 December (see question 3), so Friday's weekly closes were checked against the quote snapshot instead.
  - Quote against last weekly close: 52 of 98 are identical. The 15 London quotes are last trades in pence and sit
    0.05% to 0.9% from the official close. 18 US quotes are after-hours or weekend prints. 13 US funds carry a
    reference close below Friday's close; the daily bars for DBA, UUP and XLE confirm the weekly close (26.24, 30.49,
    60.05), so the weekly bars are right and the quote has been marked down ahead of Monday (question 3).
  - Four sector funds (XLK, XLF, XLU, XLB) came back with two years for a one-year request. The earlier year carries
    a half-price bar on 2025-12-01 for XLK, XLU and XLB (73.3 against 146.6 in the long history). The snapshot keeps
    the requested year as `weekly` and stores the other 53 bars, as returned, under `weekly_outside_request`.
  - SOXX long history: all 837 stored bars were exactly 3 times the re-fetched ones, and the 52 bars shared with
    this week's one-year series are identical. Rates: 7 shared weeks matched.
  - Options: bid is at or below ask on all 161 contracts. The chain check flags one contract (XLE 2027-02-19 72C, an
    ask with no bid); no idea uses it. Model value against the quoted mid on the four ideas: NVDA −3%, GOOGL +7%,
    GLD +9%, SPY +28%. The SPY spread sells a put 10% below the market, where implied volatility is far above the
    at-the-money level the model uses.
- **2. Calls vs outcomes.** The decision log is empty. The 11 December calls against the 18 December closes (83
  names, price only): Accumulate (2) −0.0%, Hold (11) +2.2%, Watch (30) +0.8%, Avoid (40) +1.5%, all +1.3%. No
  Accumulate or Hold name closed the week below its exit. Avoid was wrong on the week's leaders: ORCL +24.0%, SOXX
  +11.2%, NVDA +10.7%, XLK +7.8%, QQQ +5.8%. The bearish option ideas sent on Thursday moved against at once: from
  the 16 December close to the 18 December close NVDA rose 14.6%, GOOGL 6.2% and QQQ 6.1% (KWEB +0.8%, GLD −0.3%).
  One week proves nothing about the rule, but it is a fair picture of what LOW confidence means. The backtest now
  runs to 18 December: following the calls 8.2% a year against 9.5% for equal weight, and no variant passes the
  adoption test (the pullback rule wins both halves and two of three thirds, active t 0.68). The live rule is
  unchanged.
- **3. Blind spots and alert value.** `reports/2026-12-20/alert-review/` (levels of 11 December, live on GitHub from
  Thursday 17 December):
  - 7 checks ran between Thursday 14:30 and Friday 22:20 UTC. 15 conditions, 15 notices, no duplicates, all pushed.
    At Friday's close 14 were verified and 1 refuted (EUR.GBP, a one-day move that reversed).
  - "Option idea moving against" fired for NVDA, GOOGL and QQQ and all three were right. Eight revisit triggers
    fired and all eight held at the close (AMZN, AVGO, CRWD, IGV, RR., XLC, XLRE, XLY). Nothing was acted on: the
    decision log and the app's journal are empty.
  - **Missed: the Desk went two sessions without an update.** Thursday's post-market, Friday's pre-market and
    post-market runs and Saturday's weekly run were all delivered to a session that was not running, and nothing
    said so. The hourly job on GitHub kept working, which is why the alerts above exist. This ranks first.
  - **No quote for KWEB in 7 of 7 checks**, so its option idea could not be watched. Fixed below.
  - **Distributions going ex on Monday 21 December.** The quote feed's reference close sits below Friday's close for
    13 US funds: DBA −3.1%, UUP −2.3%, XLRE −1.0%, XLB and XLU −0.8%, XLE −0.7%, XLV and XLF −0.4%, XLI and XLC −0.3%,
    XLY and QQQ −0.2%, XLK −0.15%. IBKR lists no record for this year yet; last year's went ex on 22 December (DBA
    0.91237, UUP 0.92686). Levels are price-only, so Monday's close will read these as falls. No exit is in reach
    (XLY is the only Hold among them, 4.9% above its exit), but the dollar reading uses UUP.
  - BLS feed: HTTP 403 on 4 of 4 fetches. World Bank GDP for Singapore and Hong Kong timed out on 18 December and
    was carried forward.
- **4. Concentration.** Five names are rated Accumulate, 12.2% of the portfolio at max size after the 75% budget.
  Three are China A-shares (000333, 600519, 600900: 7.2%, 59% of the list) while the desk's own market reading says
  to underweight China A-shares and its proxy 3188 is Avoid. Two are utilities (600900, SSE: 6.3%, 51%). Both are
  over the 30% line. The options sleeve is again one-sided: four bearish ideas, 3.8% of the 5% cap.
- **5. Options.** Results dates for GOOGL and NVDA are not verified: treat both as spanning a report. Too wide and
  not shown: the NVDA spread, both FXI structures and both KWEB structures. Quotes are frozen from the 18 December
  close. Volume came back empty for all 161 contracts and greeks for 30 (XLE 14, FXI 10, ORCL 6); the ideas use
  neither. Greeks on deep in-the-money SPY and QQQ puts are plainly wrong as returned (delta beyond −1) and are
  stored as returned.
- **6. Coverage.** 98 of 98 instruments, none stale. `prior_close` was empty for 54 quotes. KWEB lists one regular
  expiry near the target. Macro: 30 of 30 series present, 2 carried forward. HKMA HIBOR, MAS SORA and SingStat CPI
  are still not configured.
- **Shipped this week (the one improvement): `extend-history`.** The long history stood still after 11 October, so
  the backtest window and the stress test's FX rate were ten weeks old. The new command appends each snapshot's
  finished weeks to `data/history/weekly_long`, but only to a series whose shared bars match the new data
  (`history.py`, `tests/test_extend_history.py`). It refuses a series that differs by a constant ratio (a split or
  unit change), reports last-digit restatements and keeps the stored bar, never adds a week twice, and moves the
  file's retrieval time so the loader does not cut the new weeks off again. After review it also compares week by
  week rather than by date stamp, and stops if either folder has changed since its manifest was written. First run: 97 instruments gained 10
  weeks each and the five rate series one; BA., HSBA, LLOY, SSE and ULVR had 9 restated bars between them; SOXX
  was re-fetched in post-split prices first (847 bars). The stress test's FX date is now 2026-12-18.
- **Defect fixed, with a test:** option underlyings that are not rated instruments (FXI, KWEB) now have a quote
  ticker (`option_underlyings` in `config/universe.json`), so the hourly check can watch their ideas.
- **Collection rules tightened:** the option brief now covers weekend quotes (QQQ's reference close was 676.72
  against a Friday close of 677.9) and names the stored field `snapshot_last`.
- **7. Next improvement.** A monitor notice on GitHub when the Desk's newest daily file is older than the last
  completed US session, in the same way "Weekly levels stale" works: this week two sessions went by unseen. Then:
  `daily-file` should refuse a bar whose session has not closed, and distributions should be marked on their ex-date
  so a price-only level is not read as a fall.

### 2026-12-26 (week to 25 December; the hourly job now says when the Desk update is missing)

The Saturday run started on time. A short week: the US, UK, Hong Kong and Singapore last traded on Thursday 24
December (half days) and were shut on Friday; the mainland exchanges were open on Friday. Levels are as of Friday
25 December.

- **1. Accuracy.**

  #### Data quality 2026-12-26 (vs 2026-12-20)

  - **Accuracy:** manifest verified (7 files).
    - identity: all rows on expected venue, currency and type
    - snapshot vs weekly close: no gap over 10% (London x100 for pence)
    - no weekly move over 25%
    - contract ids unchanged
    - SG dividend records unchanged
    - options: 11 underlyings, 154 contracts
  - **Coverage:** 98/98 instruments with prices (100.0%).
    - missing: none
    - stale (last bar over 10 days old): none

  Cross-checks beyond the quality command:
  - Against the 20 December snapshot, 5,057 weeks are shared and 5,041 are identical. The 16 that differ: 14
    last-digit restatements on BA., one on 3690 (67.34 to 67.36), and NOW's bar for the week of 15 December 2025,
    which came back as 31.062 against 155.31 on file (one fifth: the split applied twice). That bar is outside this
    week's one-year window, is stored unused under `weekly_outside_request`, and the long history keeps 155.31.
  - Against Thursday's daily closes on file, 82 weekly closes were compared and 3 differ, each by 0.02: 3690 71.36
    against 71.34, 1211 57.06 against 57.04, LSEG 109.56 against 109.54.
  - **Why last digits flicker.** IBKR's bars are rounded to a price grid coarser than the exchange tick on some
    lines: 0.02 for Hong Kong names priced between 20 and 100, 0.002 on some London lines. A close half-way between
    two grid points lands on either side from one pull to the next: 9988 closed at 83.85 on 23 December (quote
    snapshot: last 83.75, change −0.10) and the bar read 83.86, then 83.84. The quote snapshot gives the exact price.
  - **Mainland closes are unconfirmed.** IBKR's daily and hourly bars for all six mainland names end on Thursday
    24 December, and the quote feed still shows Thursday's last continuous trade: Stock Connect was shut on Friday
    for the Hong Kong holiday. Yet Thursday's daily bar now carries a different close for the five Connect names,
    and the weekly bar carries the same number: 000333 95.7 (94.32 read on Thursday evening; above that bar's own
    high of 94.9), 600519 1531.49 (1526.75), 601318 54.93 (54.30), 600036 44.09 (43.80; above the bar's high of
    43.84), 600900 30.91 (30.92). The only reading that fits is Friday's Shanghai and Shenzhen close attached to
    Thursday's bar. Nothing confirms it: there is no Friday bar, trade or quote, and Yahoo cannot be reached from
    the collection session. 300750 (ChiNext) has Thursday's close only. The numbers are stored as returned and each
    instrument's note says so. Run both ways, one call depends on it: 601318 is Hold on 54.93 and Watch on 54.30.
    The other five stances are the same either way.
  - Three funds came back with two years for a one-year request (SOXX 113 bars, IGV 106, NOW 106; last week it was
    XLK, XLF, XLU and XLB). The requested year is the weekly series; the rest is stored beside it, unused.
  - Quote against last weekly close: 63 of 98 identical. Ten US quotes are prints after Thursday's close (NVDA
    140.20 against 141.83, GOOGL 290.2 against 292.91, QQQ 678.0 against 680.84). Eight London quotes are within
    0.01%.
  - `extend-history`: 103 series extended by one week, none refused. 23 restated bars were listed and the stored
    bar kept (BA. 14, ULVR 4, LLOY 2, 3690 1, HSBA 1, SSE 1). Rates: the eight shared weeks matched.
  - Options: bid is below ask on all 154 contracts. **Open interest came back as 0 for all 154** (the 42 also
    quoted last week had open interest then, for example NVDA March 150P 67,815), volume was empty for all 154 and
    greeks for 71. Every strike in the ideas is therefore marked thin. Model value against the quoted mid: KWEB
    +4%, GLD +6%, NVDA +9%.
  - **Daily feed fault, 24 December.** IBKR's daily bar for 23 December carried the 24 December close, first for
    seven Hong Kong names and by the evening for all twelve, so each day move read 0.00%. Hourly bars and the quote
    snapshot's prior close agreed with the closes on file. `daily-file --previous` now takes the prior close from
    the record and lists every reply that disagrees (shipped on Thursday, with a test).
- **2. Calls vs outcomes.** The decision log and the app's journal are empty. The 18 December calls against the 25
  December closes (83 names, price only): Accumulate (5) +2.1%, Hold (9) +2.3%, Watch (30) +1.8%, Avoid (39) +2.1%,
  all +2.0%. No Accumulate or Hold name closed below its exit. Avoid was wrong on Hong Kong: 3690 +5.9%, 700
  +5.3%, 857 +5.1%, 1299 +5.0%. Last week's option ideas: SPY rose from 727.39 to 740.23 and GOOGL from 282.49 to
  292.91, both against their put spreads, and both names are now Watch, so those two ideas have no stance behind
  them; GLD 333.99 to 332.44; NVDA 141.22 to 141.83. The backtest now runs to 25 December: following the calls 8.3%
  a year against 9.6% for equal weight (worst fall −40% against −44%). No variant passes the adoption test; the
  pullback rule wins both halves and two of three thirds with an active t of 0.68. The live rule is unchanged.
- **3. Blind spots and alert value.**
  - **The new levels reached GitHub four sessions late.** The 18 December levels were merged on Thursday 24
    December at 20:23 UTC, after the week's last US session. Seven checks used them and found no market condition
    (`reports/2026-12-26/alert-review/`). Until then the hourly job ran on the 11 December levels: 13 checks from
    Monday to Thursday. It said "Weekly levels stale" on each of the four days, which was right, and sent revisit
    triggers for BA. and SHEL (22 December) and 823 (23 December) and a large move in USD.CNH (24 December). SHEL
    held above its trigger and is Accumulate this week. Nothing was acted on.
  - **Caught by hand, not by the system:** the Hong Kong feed fault above; a pre-market close for 000333 that was
    the last continuous trade and not the auction close (92.15 then 92.10 on 21 December, 94.53 then 94.32 on 24
    December); and US bars that were not final 20 minutes after the close (35 of 40 changed on 21 December). The
    post-market closes were pulled after 17:00 New York all week, and `docs/DAILY_UPDATE.md` now says so.
  - **Friday's mainland session is not in IBKR** (question 1). A weekly run on Saturday morning cannot confirm a
    Friday close for Connect names when Hong Kong is shut.
  - Every scheduled daily run reached the session this week; none was missed.
  - BLS feed: HTTP 403 on 6 of 6 fetches. Macro: 30 of 30 series fetched, none carried forward.
- **4. Concentration.** Four names are rated Accumulate, 14.7% of the portfolio at max size with the full budget.
  Three are London listings (LSEG, SHEL, SSE: 8.7%, 59% of the list). Two are rate-sensitive (XLRE property and SSE
  utilities: 9.8%, 67%) while the desk's own reading is that long yields are rising. Both are over the 30% line.
  The Hold list grew from 9 names to 17 and from a 75% to a 100% budget: Accumulate plus Hold at max size is 75.6%
  of the portfolio (43.0% last week). Five of the Holds are China A-shares, 19.7% of the portfolio, while the desk
  says to underweight China A-shares. **Stress test:** no completed window breaches the 20% limit (Covid −12.4%,
  China/oil −7.9%, 2022 −6.5%). The financial-crisis window shows −18.2% and gets no verdict, because those five
  China names have no 2007–09 history and carry 19.7% of the weight: the limit would be breached if they fell more
  than 9% in that window. The options sleeve is again one-sided: three bearish ideas, 3.0% of the 5% cap.
- **5. Options.** Three ideas: GLD and NVDA put spreads for March, a KWEB put for February. Results dates for NVDA
  and KWEB's holdings are not verified (the calendar source has no credit): treat NVDA's March expiry as spanning a
  report. Too wide and not shown: both FXI structures and the KWEB spread. Quotes are frozen from Thursday's half
  day. With open interest at zero on every contract, check live open interest before trading any of the three.
- **6. Coverage.** 98 of 98 instruments, none stale by the quality command, but see the mainland names above.
  `prior_close` was empty for 65 quotes. XLE and KWEB list one regular expiry near the targets. Bigdata.com has no
  credit, so there is again no earnings or macro calendar. HKMA HIBOR, MAS SORA and SingStat CPI are still not
  configured.
- **Shipped this week (the one improvement): "Desk daily update missing".** Last week two sessions went by with
  no Desk update and nothing said so. The hourly job on GitHub now runs `alerts --desk-check`. It reads SPY's last
  regular-session trade from the quote pulse and the newest `data/daily/<date>.json` on any branch
  (`daily_file.newest_session`; the daily update is pushed to its own branch and reaches main only on merge). Five
  hours after that trade, if no branch holds a file for that session, it sends one WARN a day
  (`alert_state.desk_update_missing`). A holiday needs no calendar: nothing trades, so the last trade stays on the
  session before. Three tests cover the rule, the branch scan and the command. After review the job also runs on
  Saturday morning, once Friday's grace period is over, so a missed Friday update is flagged before the weekend
  and not on Monday; the weekly alert review no longer counts that weekend check as one made on stale levels.
- **Also shipped, on Thursday:** `daily-file --previous` (question 1), with a test built from that day's numbers.
- **Collection rules tightened:** `docs/DAILY_UPDATE.md` now says to collect only final closes (US lines an hour
  after the close, FX after 17:00 New York) and that a Shenzhen Connect close read before the evening is
  provisional.
- **7. Next improvement.** The quality review should compare each instrument's last daily bar with the last session
  its market traded that week, and mark the week close unconfirmed when the daily series stops early: this week it
  passed six mainland names whose Friday session IBKR did not have. Then: `daily-file` should refuse a bar pulled
  before its session is final, and distributions should be marked on their ex-date.

### 2027-01-02 (week to 1 January; the quality review now confirms every week close against the daily record)

The Saturday run started on time. A short week: every market here last traded on Thursday 31 December (half days
in London and Hong Kong) and was shut on Friday 1 January. Levels are as of Friday 1 January.

- **1. Accuracy.**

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

  Cross-checks beyond the quality command:
  - Against the 26 December snapshot, 5,081 weeks are shared and 5,060 are identical. All 21 that differ are ULVR,
    each by 0.001 (47.446 to 47.445): last-digit restatements.
  - **Week closes, by the new check** (see Shipped): 98 compared with Thursday's daily closes, 96 identical; LSEG
    110.86 against 110.84 and NG. 12.606 against 12.604 are the feed's price grid.
  - Three funds came back with extra years for a one-year request (NOW 106 bars, XLK 106, PANW 159). The requested
    year is the weekly series; the rest is stored beside it, unused.
  - **Quotes are weekend prints for 21 US names.** Their last price is time-stamped Saturday 2 January, 03:33 to
    08:01 UTC, and several are far from Thursday's close: USO 144.32 against 136.25 (+5.9%), XLE 65.49 against
    62.74 (+4.4%), ORCL 106.58 against 111.04 (−4.0%), NVDA 130.8 against 134.85 (−3.0%), QQQ 649.30 against 662.52
    (−2.0%), SPY 713.0 against 723.41 (−1.4%). Levels and sizes use Thursday's close. The prints say Monday may
    open with oil higher and technology lower; nothing in the pack says why (see 3). Quote against last weekly
    close: 45 of 98 identical; the 15 London quotes are within 0.01%.
  - `extend-history`: 103 series extended by one week, none refused. 40 restated bars were listed and the stored
    bar kept (ULVR 21, BA. 14, LLOY 2, 3690 1, HSBA 1, SSE 1). Rates: the eight shared weeks matched.
  - Options: bid is below ask on all 161 contracts. Open interest came back as 0 on all 161 for the second week,
    volume was empty on all 161 and greeks on 80. Model value against the quoted mid: XOM +4%, GLD +7%, NVDA +10%,
    XLE −7%, SPY +23%. SPY's gap is the model and not the quotes: it prices both legs at the long leg's volatility
    (15.6%), and the 650 put it sells is quoted at 23.2%. One odd greek is copied as returned: theta of −0.896 on
    the SPY March 725 put against −0.081 on April's.
  - The option collector no longer retypes replies: it reads each IBKR reply from its session log and pipes it
    into the save scripts. All 1,129 numbers in `options.json` equal the logged replies, and 505 chain rows carry
    the same contract ids as last week.
  - **Daily feed fault on the half day, again.** On Thursday 31 December IBKR's daily bar for 30 December came back
    carrying the 31 December close: six Hong Kong names at 13:45 UTC, ten by the evening. The same happened on 24
    December, the last half day. `daily-file --previous` kept the closes on record and listed each one; the quote
    snapshot's last price minus its change agreed with the record for all six checked.
  - **000333 read before the evening was not the close on six sessions of six** (this week 95.70 then 95.24, 95.30
    then 95.16, 95.28 then 95.21, 94.48 then 94.12). The morning bar carries the last continuous trade; the
    closing-auction price arrives later. The four Shanghai names matched morning and evening on all four days.
  - 600519 on 31 December: the daily and weekly bars say 1568, the same as the day before; the last trade before
    the closing auction was 1571.0. Two pulls agree, the second with full-day volume, so 1568 is stored. Monday's
    quote snapshot will state the prior close. The stance is Hold on either number.
- **2. Calls vs outcomes.** The decision log and the app's journal are empty. The 25 December calls against the 1
  January closes (83 names, price only): Accumulate (4) 0.0%, Hold (17) +0.1%, Watch (29) −1.6%, Avoid (33) −0.1%,
  all −0.6%. No Accumulate or Hold name closed below its exit. XLRE, rated Accumulate, fell 3.3% and is now Watch.
  Watch was the weakest group (UNG −13.5%, ORCL −7.5%, GOOGL −4.0%); eight Watch names are now Avoid, UNG and ORCL
  among them. Avoid was
  wrong on CPER +9.4%, 1211 +5.0% and 300750 +4.0%, and right on NVDA −4.9% and SOXX −4.3%. All three of last
  week's option ideas moved their way: GLD 332.44 to 326.88, NVDA 141.83 to 134.85, KWEB 22.57 to 21.72. The
  backtest now runs to 1 January: following the calls 8.3% a year against 9.6% for equal weight (worst fall −40%
  against −44%). No variant passes the adoption test; the pullback rule wins both halves and two of three thirds
  with an active t of 0.68. The live rule is unchanged.
- **3. Blind spots and alert value.**
  - **GitHub ran 16 of 315 scheduled alert checks (5%).** The job is scheduled every 20 minutes on weekdays; it
    ran about three times a day, with gaps of six to eight hours, and "Monitor heartbeat gap" went out on four
    mornings. Both Saturday slots added last week (02:27 and 03:27 UTC on 2 January) did not run, so the "Desk
    daily update missing" check has not yet run on a Saturday. The alert review ranks this first. It cannot be
    fixed in the repository: GitHub drops scheduled runs on a quiet repository. **Owner action**, first raised on
    18 October: an outside scheduler (for example cron-job.org, hourly) sending
    `POST https://api.github.com/repos/dickenschui/global-investment-analysis/actions/workflows/hourly-alerts.yml/dispatches`
    with the body `{"ref":"main"}`, the header `Accept: application/vnd.github+json`, and a fine-grained GitHub
    token with Actions read and write on this repository as the bearer token, stored only in that scheduler.
  - What did run was accurate (`reports/2027-01-02/alert-review/`): 9 market conditions, 9 notices, no duplicates,
    6 pushed. At the close 8 were verified and 1 refuted (GSK crossed its trigger of 19.217 on Tuesday and closed
    the week at 19.176). CPER's +10% day was sent as URGENT at 16:18 UTC on Thursday. Nothing was acted on.
  - The 25 December levels reached main on Monday 28 December at about 10:30 UTC. One check that morning still
    used the 18 December levels and said so.
  - **No headline source explains a move.** Neither of the two WARN or URGENT moves had a matching headline, and
    nothing in the pack accounts for Saturday's prints in oil and technology. The BLS feed failed on 7 of 7
    fetches (HTTP 403); Bigdata.com still has no credit.
  - Every scheduled daily run reached the session: eight Desk updates and two holiday notes.
  - Macro: 30 of 30 series fetched every day; on 1 January the four Treasury par yields were carried forward
    (no holiday quote).
  - Process slip: on 31 December a collector made one read-only call to the Notion connector that it had no reason
    to make. Collectors are now told to use the market-data tools only.
- **4. Concentration.** Five names are rated Accumulate, 23.9% of the portfolio at max size with the full budget
  (18.0% at this week's 75%). **Three of the five are oil and gas** (SHEL, XLE, XOM: 13.5%, 56% of the list), and
  XLE holds XOM. That is over the 30% line, in one driver, while the desk's own reading is "oil: no clear trend".
  Three are London listings (SHEL, SSE, ISF: 13.1%, 55%). Accumulate plus Hold at max size is 76.3% of the
  portfolio (75.6% last week). Five of the 17 Holds are China A-shares, 16.8% of the portfolio, while the desk says
  to underweight China A-shares. **Stress test:** no completed window breaches the 20% limit, but the Covid window
  is now −16.6% (−12.4% last week) with more energy in the book; China/oil −9.3%, 2022 +1.7%. The financial-crisis
  window shows −18.3% and gets no verdict: the five China names have no 2007–09 history and carry 16.8% of the
  weight, so the limit would be breached if they fell more than 10% in that window. The options sleeve repeats the
  oil tilt: two of its five ideas are bullish oil (XOM, XLE).
- **5. Options.** Five ideas, 4.9% of the 5% sleeve: put spreads on SPY, GLD and NVDA, a call spread on XOM and a
  call on XLE, all for 19 March. Results dates for XOM and NVDA are not verified (the calendar source has no
  credit): treat both March expiries as spanning a report. Too wide and not shown: both ORCL, FXI and KWEB
  structures and the XLE spread. Quotes are frozen from Thursday, and Saturday's prints sit well away from
  Thursday's close for three of the five underlyings (SPY, NVDA, XLE), so the XLE 66 call and the SPY 725 put will
  price very differently on Monday. With open interest at zero on every contract, check live open interest and
  re-price before trading any of them.
- **6. Coverage.** 98 of 98 instruments, none stale, every week close confirmed by the daily record.
  `prior_close` was empty for 70 quotes. XLE lists one regular expiry near the targets; KWEB lists February and
  May with nothing between. There is again no earnings or macro calendar. HKMA HIBOR, MAS SORA and SingStat CPI
  are still not configured.
- **Shipped this week (the one improvement): the quality review confirms each week close.** Last week six
  mainland closes had to be found by hand: the weekly bar carried a close that no session on record had. The
  `quality` command now compares every instrument's last weekly close with the close in the week's last daily file
  (`quality.week_close_check`; the newest `data/daily/<date>.json` within a week of the snapshot, or `--daily`).
  Identical is confirmed; a difference up to 0.05% is the feed's price grid; anything larger is listed as
  UNCONFIRMED with both numbers; a daily bar from another week is not compared and says so; no daily file at all
  is reported and not passed over. On last week's files it lists exactly the four names whose stance could
  have depended on it (601318 54.93 against 54.3, 000333, 600036, 600519). Three tests, one on those real files.
- **Also shipped, on Monday 28 December:** `daily-file --accept-prior SYMBOL=evidence`, for the case where the
  reply is right and the record is not (Stock Connect after a Hong Kong holiday the mainland traded through), with
  a test; and `docs/DAILY_UPDATE.md` now covers a session where one market is shut.
- **Corrected:** the Desk said "confirm on Friday's close" in a week whose last close was Thursday's. It now says
  "the week's last close" (`app_data.py`, `app/index.html`, `docs/DAILY_UPDATE.md`).
- **Pages read end to end.** Before each of the eight pages was updated, a separate reader went through the whole
  page. Nothing they found is new this week and nothing changes a number, but it is listed so it is not lost:
  - **Singapore staging level above the market: the owner's decision.** For the four in-band names that yield more
    than 7%, the plan says "a third at the 7% price", and that price is above the market: ME8U 1.763 against 1.620,
    M44U 1.038 against 1.010, A17U 2.144 against 2.130, N2IU 1.121 against 1.120. It was already so last week for
    ME8U and M44U. The Handbook stages in thirds at "now, the 7% yield price, after the trend repairs"; the
    Decision Desk says to use the 7% and 8% prices for the second and third tranche. So either the second third is
    due now, or the next level is the 8% price (ME8U 1.543, M44U 0.908, A17U 1.876, N2IU 0.981). The rule text is
    unchanged until the owner chooses; the weekly email says so.
  - Decision Desk: the "% away" under an exit is last ÷ exit − 1, not the fall from the last price (PANW shows
    −60.4%; the fall to its exit is 37.7%). Sizes use the same figure, which makes them smaller than a fall-based
    figure would. Not changed: it is a sizing rule.
  - Rule Evidence: the header runs to 1 January and the strategy section to 25 December (the last week has no
    forward return yet), and the t-statistic of −0.43 on non-overlapping samples sits beside a pooled spread of the
    opposite sign (+0.2% against −0.4%). The page should explain both.
  - Monitor: "Volatility elevated" is set by the level of the VIX (16 to 25) and shown beside "17.7 against a
    40-week average of 18.3", which reads as a contradiction. Two of the four "changed" lines are the same reading
    with a new number.
  - UK page: the FX note speaks of "a USD-based investor" while the mandate's base currency is sterling. Brief:
    "Constructive on no market" when no market is in an up-trend. Several pages carry "9 Oct" notes twelve weeks
    old and a footnote mark with no footnote.
- **7. Next improvement.** The hourly checks are the weakest part of the system and need the owner action above.
  In the repository, next: mark a Shenzhen Connect close read before the evening as provisional in the pre-market
  file and on the Desk, since it has been wrong six times in six. Then: `daily-file` should refuse a bar pulled
  before its session is final, distributions should be marked on their ex-date, and the page generator should
  write the wrapper the published pages need.
