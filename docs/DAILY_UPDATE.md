# Daily updates of the Global Investment Desk

The Desk at https://claude.ai/artifact/G7LaSQYJscDLYKNAFNu4Fn is republished twice every weekday:

- **Post-market** (16:20 New York): that session's official closes for every instrument, with a digest.
- **Pre-market** (08:41 New York): the Hong Kong, China and Singapore closes of the session about to open, with a digest.

**What changes daily and what does not.** Only the closes change. Stances, buy zones, exits and revisit
triggers stay those of the latest weekly refresh (`reports/<date>/`): the rules were tested on weekly closes and the
Handbook acts on the week's last close (Friday's, or the last session before it in a holiday week), so a daily
close below an exit is a warning for that close, not a new decision.
Read-only against markets: in IBKR use only `get_price_history` and `get_price_snapshot`; never place orders, create
alerts or watchlists, or touch account tools. Copy numbers exactly; never estimate.

## Post-market update

1. **Start from main.** `git fetch origin main`, check out the working branch and merge `origin/main`.
   Use the latest `reports/<date>/` and `data/snapshots/<date>/` (the newest dates).

2. **Collect the bars**, saving each reply as it arrives so a restart loses nothing. Ask what is left:

   ```bash
   .venv/bin/global-research daily-file --snapshot data/snapshots/<date> --bars <scratch>/bars-<session date>.jsonl --list
   ```

   For each instrument listed call `get_price_history` with its `contract_id` and `security_type`,
   `step: "ONE_DAY"`, `step_count: 3`, `outside_rth: false`. Pass the `exchange` for everything except US stocks and
   ETFs (leave it out for those: SMART answers when a single venue does not). IBKR allows about 30 requests a
   minute: send at most four calls at a time, and after each batch append one line per reply to the bars file:

   ```json
   {"s": "LSEG", "t": ["2026-12-15T08:00:00Z", "2026-12-16T08:00:00Z", "2026-12-17T08:00:00Z"], "c": [104.96, 105.26, 104.8]}
   ```

   `t` and `c` are the reply's `time` and `close`, copied exactly. Retry a failed call once in a later batch. Run
   `--list` again until it prints `[]`; after a restart it lists only what is still missing.

   **Collect only closes that are final.** A US bar pulled 20 minutes after the close changed afterwards (35 of 40
   on 21 December 2026), and the FX session ends at 17:00 New York. Collect the US lines at least an hour after the
   US close and the FX lines after 17:00 New York; when the task fires earlier, collect the UK and Asian lines
   first and come back for the rest. A Shenzhen Connect line (000333) read before the evening shows the last
   continuous trade, not the closing auction (94.53 against 94.32 on 24 December), so the pre-market file's close
   for it is provisional.

3. **Write the daily file** for the New York session date:

   ```bash
   .venv/bin/global-research daily-file --snapshot data/snapshots/<date> --bars <bars file> \
       --session-date <session date> --previous data/daily/<prior session date>.json \
       --out data/daily/<session date>.json
   ```

   It takes, for each instrument, the bar that belongs to that session (FX bars open the evening before; a bar
   still forming for the next session is never used) and lists the rest as missing with the reason. With
   `--previous`, the prior close is the close on record for the prior session, and every name whose reply gives
   a different prior bar is printed with both values. A last-digit difference is the feed's rounding. A larger one
   means the feed rewrote yesterday's bar or yesterday's file was not final: check the name's hourly bars and
   `get_price_snapshot` (`last`, `change`, `prior_close`), and say in the commit which was right. Where the
   reply is the one that is right, run the command again with `--accept-prior "SYMBOL=<the evidence>"` for that
   name: the reply's prior close is kept and the file records why. (Stock Connect names after a Hong Kong holiday
   that Shanghai and Shenzhen traded through: IBKR puts the missed session's close on the bar before it.) It exits
   non-zero when more than a tenth of the closes are missing: do not publish then; say what failed. If no US line
   has a bar for the session, it was a US market holiday: publish nothing and say so in one line.

   **One market shut, the US open** (a London bank holiday, a Hong Kong or Singapore holiday): every name on that
   market has no bar for the session, which alone passes the one-tenth gate. That is not a failed collection.
   Check that all of that market's replies end on its last session, then build with `--groups` naming every other
   group (`credit us_equity us_sector_macro uk sg hk_cn` less the one that was shut). The file then lists only the
   markets that traded, the Desk shows no daily close for the rest, and the digest says which market was shut.

4. **Build the data file:**

   ```bash
   .venv/bin/global-research app-data --reports reports/<date> --snapshot data/snapshots/<date> \
       --state-dir data/state --daily data/daily/<session date>.json --out app/data.json
   ```

   It prints how many names were priced, the exceptions, and any lines missing, stale (no bar for that session) or
   **to check**: further from the weekly close than 25%, or five weekly standard deviations if wider. A name to
   check is held back from the exit and buy-zone tests, because a unit, contract or split error looks the same as a
   real move.

5. **Check every name to check.** Call `get_price_history` for it with `step: "ONE_WEEK"`, `period:
   "THREE_MONTHS"`, `include_corporate_actions: true`.
   - No split or other corporate action since the levels' date, and the weekly closes lead to today's close: the
     move is real. Re-run step 3 with `--verified "SYMBOL=<the evidence in one sentence>"` for each such name, then
     step 4. A verified close is tested against the levels like any other, so a real fall through an exit shows as
     an exit breach.
   - A split since the levels' date: add it to `config/splits.json` with the IBKR evidence. `app-data` and the
     hourly alerts then divide that instrument's levels by the ratio until a weekly refresh postdates the split.
     Re-run step 4 and check the name again.
   - Anything else (wrong contract, bad bar): leave it held back and report it.

6. **Publish** with the Artifact tool: read the artifact, read its `data.json`, then publish `app/index.html` to
   its URL with `files: {"data.json": "app/data.json"}`, omitting `capabilities`.

7. **Record and send.** Commit `data/daily/<session date>.json` and `app/data.json` (and `config/splits.json` if it
   changed) to the working branch and push; keep one open pull request from it to main. Send a digest of at most
   five lines (session date and names priced; exit breaches first; the largest moves against the weekly levels;
   gaps; the Desk link) to Telegram (Zapier TelegramCLIAPI send_message, chat_id 979860585, format html,
   disable_link_preview true) and by Gmail to dickenschui@gmail.com, subject "Desk post-market · <date>".

   The hourly job on GitHub watches for this push (`alerts --desk-check`). Five hours after SPY's last trade, if no
   branch holds `data/daily/<that session>.json`, it sends "Desk daily update missing", once a day until the file
   lands. A holiday needs no calendar: nothing trades, so the last trade stays on the session before. The job
   also runs on Saturday morning, so a missed Friday update is flagged before the weekend.

## Pre-market update

Before the US bell the Desk is republished with the Asian closes of the session that is about to open. The US and UK
lines keep the previous session's official closes: nothing is re-priced live.

1. Start from main as above. On a US market holiday send one line saying so and stop. The US file is the latest
   `data/daily/<date>.json`.
2. Collect as in step 2 above, for the Hong Kong, China and Singapore instruments only (33 names): add
   `--groups hk_cn sg` to the `--list` command.
3. Write `data/daily/<today>-asia.json` with `daily-file ... --groups hk_cn sg --session-date <today>
   --previous data/daily/<US date>.json`. The file
   records the symbols attempted, so only those count as missing; a closed market's names are missing with the
   reason.
4. Build with both files: `app-data ... --daily data/daily/<US date>.json --overnight data/daily/<today>-asia.json`.
   Check every name to check as in step 5 above. Publish as in step 6; commit the Asia file and `app/data.json`.
5. Send the Desk link with a digest of at most five lines (exit breaches from the last US close first, then the
   overnight Asia flags, then gaps and how old the US closes are) to Telegram and Gmail as above, subject
   "Desk pre-market · <date>".
