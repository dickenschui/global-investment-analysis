# Data collection brief (read-only market data)

Repo: /home/user/global-investment-analysis. Universe: config/universe.json. You handle ONLY instruments whose "group" equals <group>.

Tools: load Interactive Brokers MCP tools via ToolSearch with query
"select:mcp__Interactive_Brokers_IBKR__search_contracts,mcp__Interactive_Brokers_IBKR__get_price_history,mcp__Interactive_Brokers_IBKR__get_price_snapshot".
READ-ONLY: never call order, alert, watchlist or account tools.

For each instrument:
1. search_contracts to resolve the contract. Pick the PRIMARY listing that matches the config (US -> NASDAQ/NYSE/ARCA; UK -> LSE, currency GBP; SG -> SGX; HK -> SEHK; China A-shares -> SEHKNTL/SEHKSZSE (Stock Connect) or SSE/SZSE; FX -> security_type CASH, exchange IDEALPRO, e.g. symbol "GBP" with currency USD; VIX -> IND on CBOE). If nothing credible matches, record status "unavailable" with a note. Never substitute a different company.
2. get_price_history: period "ONE_YEAR", step "ONE_WEEK", outside_rth false, correct security_type, exchange = the contract's native exchange for non-US (omit for US stocks/ETFs). For groups "uk" and "sg" set include_corporate_actions true.
3. get_price_snapshot with market_data_names ["last","prior_close","change","dividend_yield","historical_vol","misc_statistics","top_status"] (pass native exchange for non-US).

Output: ONE file data/snapshots/<YYYY-MM-DD>/<group>.json, written by a Python script you create in the scratchpad (not in the repo), with this schema:
{"group": str, "source": "Interactive Brokers via MCP", "retrieved_at_utc": ISO time,
 "instruments": [{
   "symbol": config symbol, "status": "ok" | "partial" | "unavailable", "note": str,
   "contract_id": int|null, "exchange": str|null, "currency": str|null, "security_type": str|null, "ibkr_description": str|null,
   "snapshot": {"last": num|null, "prior_close": num|null, "change_pct": num|null, "dividend_yield_pct": num|null,
                "historical_vol_30d": num|null, "high_52w": num|null, "low_52w": num|null, "data_status": str|null},
   "weekly": {"time": [ISO strings exactly as returned], "close": [numbers exactly as returned]},
   "dividends": [{"ex_date": str, "amount": num, "currency": str|null, "type": str|null, "raw": str}]   # uk/sg only, verbatim from corporate actions; [] if none returned
 }]}

Rules (audit-grade):
- Copy numbers EXACTLY as the tool returned them. Do not round, estimate, interpolate, or compute anything. Missing -> null.
- Keep time and close arrays the same length and in returned order.
- A collection made before Friday's New York close (21:00 UTC) returns a bar for the week still trading. The loader
  leaves out any bar whose week had not finished at the file's `retrieved_at_utc`, so the levels are dated to the last
  completed week. If you omit that bar from the file yourself, say so in the instrument's note.
- After writing, run a check script: valid JSON, every config symbol of your group present exactly once, len(time)==len(close) for each, closes all > 0.
- Final message: a short table of symbol / status / contract_id / exchange / currency / n_weekly_bars, plus any notes. Do not git commit.

## Rates and volatility curve (weekly, main session)

Refresh `data/history/weekly_long/rates.json` each week so the monitor's curve readings stay current
(the monitor skips them and says "refresh rates.json" when the file ends more than 10 days before the snapshot).
Call `get_price_history` with security_type IND, exchange CBOE, step ONE_WEEK, step_count 6, outside_rth false for
each series below, save `time` and `close` as one `{"s","t","c"}` line per series in a scratch file, and pass that
file to `extend-history --rates-bars` (see "Seal and check"). Use step_count 1000 only to rebuild a series:

| Symbol | contract_id | Series | Scale |
|---|---|---|---|
| IRX | 416748 | 13-week T-bill yield | ten times the yield in percent |
| FVX | 416730 | 5-year Treasury yield | ten times the yield in percent |
| TNX | 416921 | 10-year Treasury yield | ten times the yield in percent |
| TYX | 416933 | 30-year Treasury yield | ten times the yield in percent |
| VIX3M | 47511905 | 3-month S&P 500 volatility | points |

Copy `time` and `close` verbatim. Use closes only: the high and low fields carry bad prints. `curve.load_rates` rejects a yield above 25%, which catches a lost ×10 scale.

## Seal and check the week's data (main session, after everything above)

1. `global-research manifest data/snapshots/<date>` once every file, including `options.json`, is written.
   A file added later counts as "extra" and the loader then refuses the folder.
2. Bring the long history up to the same week, then seal it:

   ```bash
   .venv/bin/global-research extend-history --snapshot data/snapshots/<date> \
       --rates-bars <scratch file of {"s","t","c"} lines for IRX, FVX, TNX, TYX, VIX3M>
   .venv/bin/global-research manifest data/history/weekly_long
   ```

   The command appends only finished weeks, and only to a series whose shared weeks match the new data (compared
   week by week, so a bar stamped on another day of the same week is still checked). It first checks both folders
   against their manifests and stops if either has changed since it was sealed. For the rates a short fetch is
   enough (`step_count 6`): it needs a few stored weeks to check against, not the whole series.
   A non-zero exit lists the instruments it refused and why. "A split or unit change" means IBKR has restated the
   whole series: fetch that instrument again with `step_count 1000`, replace its stored bars, say so in its note
   and write the history manifest again before running the command (SOXX, 3-for-1 on 5 November 2026, was replaced
   this way on 20 December). Last-digit restatements of old bars are listed and the stored bar is kept. The backtest and the stress test read this folder, so a week skipped here
   leaves both a week behind.
3. `global-research quality --snapshot data/snapshots/<date> --previous data/snapshots/<last week> --out reports/<date>/quality`.
   A non-zero exit means a changed file or an identity problem (wrong venue, currency, type or contract id): fix it before
   running the monitor. Paste `quality.md` into the week's Improvement Log entry (questions 1 and 6).
   The review also compares every week close with the close on record in the week's last daily file (the newest
   `data/daily/<date>.json` within a week of the snapshot, or `--daily <file>`). A difference up to 0.05% is the
   feed's price grid. A larger one is listed as UNCONFIRMED: the weekly bar carries a close that the last session on
   record does not have (on 26 December 2026, four Stock Connect names whose Friday session IBKR did not have).
   Check each with the hourly bars and `get_price_snapshot`, say in the instrument's note what was found, and run
   the monitor both ways if a stance depends on it. "No daily file for the week" means the Desk was not updated.
4. Before the monitor, bring in the latest official macro snapshot from the default branch
   (`git fetch origin main && git checkout origin/main -- data/macro`), where the daily workflow commits it.
