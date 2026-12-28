"""Build a data/daily/<date>.json file from IBKR daily bars saved as they were collected.

The collector (docs/DAILY_UPDATE.md) appends one JSON line per instrument to a scratch file as each reply arrives:
{"s": symbol, "t": [bar times], "c": [closes]}, copied from get_price_history. This module picks, for every
instrument, the bar that belongs to the session date, so a bar still forming for the next session (London and FX in
the European morning) is never taken as a close, and a holiday shows up as missing instead of repeating an old bar.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
from pathlib import Path

from . import data
from .app_data import BAR_SHIFT_HOURS

SOURCE = "IBKR get_price_history ONE_DAY, outside_rth false, values as returned; bar chosen by session date"
MAX_MISSING_SHARE = 0.1    # docs/DAILY_UPDATE.md: with more than a tenth of the closes missing, do not publish


def instruments(snapshot_dir: str | Path, groups: list[str] | None = None) -> list[dict]:
    """What to collect: symbol, contract_id, exchange and security_type for each snapshot row, optionally only the
    named group files (e.g. hk_cn, sg for the pre-market update)."""
    want = {g if g.endswith(".json") else g + ".json" for g in groups} if groups else None
    return [{"symbol": r["symbol"], "contract_id": r.get("contract_id"), "exchange": r.get("exchange"),
             "security_type": r.get("security_type"), "group": f[:-5]}
            for f, r in data.snapshot_rows(snapshot_dir) if want is None or f in want]


def read_bars(path: str | Path) -> dict[str, dict]:
    """symbol -> its last saved line (a retry replaces an earlier reply). Blank and truncated lines are skipped:
    the file is appended to while collecting and a restart can cut the last line short."""
    out = {}
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("s") and row.get("t") and len(row["t"]) == len(row.get("c") or []):
            out[row["s"]] = row
    return out


def session_of(bar_time: str) -> str:
    t = dt.datetime.fromisoformat(bar_time.replace("Z", "+00:00"))
    return (t + dt.timedelta(hours=BAR_SHIFT_HOURS)).date().isoformat()


def _usable(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def build(bars: dict[str, dict], symbols: list[str], session_date: str, *, retrieved_at_utc: str,
          listed: bool = False, verified: dict[str, str] | None = None, previous: dict | None = None,
          accept_prior: dict[str, str] | None = None) -> dict:
    """The daily file for `session_date`. `listed` records the symbols attempted (a pre-market Asia file), so only
    those count as missing. `verified` maps a symbol held back as "to check" to the evidence that its move is real.
    `previous` is the prior session's daily file: where it holds a close for the very bar this reply gives as the
    prior one, that close on record is the prior close, and a reply that disagrees is listed under
    "prior_restated". The feed can rewrite yesterday's bar (on 24 December 2026 seven Hong Kong bars for the 23rd
    carried the 24th's close), which would otherwise show the day's move as zero. The record is not always the
    one that is right: `accept_prior` maps a symbol to the evidence that this reply's prior bar is the true prior
    close (on 28 December 2026 Thursday's bar carried Friday's Shanghai close, a session Stock Connect did not
    trade), and that reply is then kept and listed under "prior_accepted"."""
    closes, missing, restated, accepted = {}, {}, {}, {}
    accept_prior = accept_prior or {}
    record = (previous or {}).get("closes") or {}
    for s in symbols:
        b = bars.get(s)
        if not b:
            missing[s] = "no bars returned"
            continue
        days = [session_of(t) for t in b["t"]]
        if session_date not in days:
            missing[s] = f"no bar for {session_date} (latest is {days[-1]})"
            continue
        i = days.index(session_date)
        if not _usable(b["c"][i]):                 # app-data drops such a row, so it must count as missing here
            missing[s] = f"no usable close for {session_date} (got {b['c'][i]!r})"
            continue
        prior = b["c"][i - 1] if i and _usable(b["c"][i - 1]) else None
        kept = record.get(s) or {}
        if i and kept.get("bar_time") == b["t"][i - 1] and _usable(kept.get("close")) and kept["close"] != prior:
            if s in accept_prior and prior is not None:
                accepted[s] = {"bar_time": b["t"][i - 1], "reply": prior, "record": kept["close"],
                               "evidence": accept_prior[s]}
            else:
                restated[s] = {"bar_time": b["t"][i - 1], "reply": prior, "record": kept["close"]}
                prior = kept["close"]
        closes[s] = {"close": b["c"][i], "prior_close": prior, "bar_time": b["t"][i]}
    doc = {"session_date": session_date, "source": SOURCE, "retrieved_at_utc": retrieved_at_utc}
    if listed:
        doc["instruments"] = list(symbols)
    doc["closes"], doc["missing"] = closes, missing
    unused = sorted(set(accept_prior) - set(accepted))
    if unused:
        raise ValueError(f"accept-prior names whose reply does not differ from the record: {', '.join(unused)}")
    if restated:
        doc["prior_restated"] = restated
    if accepted:
        doc["prior_accepted"] = accepted
    if verified:
        unknown = sorted(set(verified) - set(closes))
        if unknown:
            raise ValueError(f"verified names without a close for {session_date}: {', '.join(unknown)}")
        doc["verified"] = dict(verified)
    return doc


def too_many_missing(doc: dict, symbols: list[str]) -> bool:
    return len(doc["missing"]) > MAX_MISSING_SHARE * len(symbols)


def newest_session(repo: str | Path = ".") -> str | None:
    """The newest session with a data/daily/<date>.json in the checkout or on any fetched remote branch.

    The daily update is pushed to its own branch and reaches main only when its pull request is merged, so main
    alone would look a session or more behind. Pre-market "-asia" files are not sessions. None when nothing is found
    (not a repository, no daily files)."""
    names = {p.name for p in (Path(repo) / "data/daily").glob("*.json")}
    try:
        refs = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname)", "refs/remotes"],
                              capture_output=True, text=True, check=True).stdout.split()
        for ref in refs:
            out = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", ref, "data/daily/"],
                                 capture_output=True, text=True)
            names |= {Path(n).name for n in out.stdout.split()}
    except (OSError, subprocess.CalledProcessError):
        pass
    sessions = sorted(n[:-5] for n in names if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", n))
    return sessions[-1] if sessions else None
