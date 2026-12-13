---
name: copycat-13f
description: Report what large fund managers started, added to, trimmed and sold out of last quarter, from their SEC 13F filings, and which Desk names they touched. Use when asked about 13F, "what did Buffett / Berkshire / Ackman / Burry / Tepper / Bridgewater buy or sell", institutional or "smart money" holdings changes, or copycat ideas for the Desk. Read-only; never turns a filing into an order.
---

# 13F copycat

Two steps, because the SEC refuses cloud machines (this container and GitHub Actions alike).

## 1. Fetch (on the user's own computer)

```
EDGAR_CONTACT="Name email@example.com" python3 scripts/f13_fetch.py
git add data/holdings/13f && git commit -m "13F holdings" && git push
```

- Managers come from `config/13f-managers.json`. Each CIK is checked against the SEC's own name (`expect`); a mismatch is skipped and reported, never loaded. To add a manager, add `cik`, `label` and `expect` there.
- Never put the user's email in the repo, a commit or a prompt. They set `EDGAR_CONTACT` themselves.
- In the cloud, if `data/holdings/13f/` is missing or older than the latest quarter's 45-day deadline (15 Feb, 15 May, 14 Aug, 14 Nov), say so and give the command above. Do not try to reach sec.gov.

## 2. Report (anywhere)

```
.venv/bin/global-research copycat --out reports/<date>/copycat
```

Output per manager: quarter compared, filing date and lag in days, counts of new / added / trimmed / exited, the top lines by value moved, and **Desk names** touched (via `config/13f-cusip-map.json`).

- Changes are in **shares**, which compare across quarters. Value is shown as filed and never used to classify.
- Puts and calls are separate lines, never netted against the stock.
- Sub-manager rows for the same CUSIP are summed before comparing.
- `split?` means the share count changed while value per share moved by 1.6x or more, which looks like a split, not a trade. Check the corporate action before calling it buying or selling.
- "An amendment exists" (on either quarter) means a 13F-HR/A was filed for that quarter. It is listed, not merged; say so if the manager matters.

## Mapping CUSIPs to Desk symbols

The report lists unmapped issuers among the top lines. Add an entry to `config/13f-cusip-map.json` only from the filing's own CUSIP and issuer name, matched to a symbol in `config/universe.json`. Never type a CUSIP from memory.

## How to present it

1. Lead with Desk names touched, then the largest new and exited positions.
2. Always state the lag: a 13F shows positions as of quarter end, filed up to 45 days later. The trade may already be reversed.
3. It is evidence, not a rule. It does not change Accumulate or Avoid unless a variant using it passes `backtest.ADOPTION_TEST` (both halves, all three thirds, active t ≥ 2).
4. Read-only: no orders, alerts or watchlists, and no IBKR account tools.
