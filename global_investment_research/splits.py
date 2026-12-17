"""Stock splits that took effect after the week's levels were set.

A week's levels (last close, buy zone, exit, revisit trigger) are in the share units of the week they were computed.
If an instrument splits before the next weekly refresh, every later close and quote is in the new units and would be
compared with levels in the old ones: a 3-for-1 split reads as a 67% fall through the exit. config/splits.json lists
splits with their evidence. A split dated after the decisions' as_of, and on or before the session being priced,
divides that instrument's price levels by its ratio: a session before the split is still in the old units, and an
announced split does nothing until its date. A weekly refresh dated on or after the split already has levels in the
new units, so the entry stops applying by itself. Raw report and snapshot files stay as written.

Add an entry only when the snapshot behind the levels was collected before the split took effect.
"""
from __future__ import annotations

import json
from pathlib import Path

PRICE_KEYS = ("last", "stop", "trigger")


def load(path: str | Path) -> list[dict]:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8"))["splits"] if p.exists() else []


def _applies(s: dict, as_of: str, until: str) -> bool:
    return as_of < s["date"] <= until          # ISO dates compare as text


def ratios(splits: list[dict], as_of: str, until: str) -> dict[str, float]:
    """symbol -> combined ratio of the splits dated after `as_of` and on or before `until`, the date of the prices
    the levels are compared with (a daily file's session date, or today for live quotes)."""
    out: dict[str, float] = {}
    for s in splits:
        if _applies(s, as_of, until):
            out[s["symbol"]] = out.get(s["symbol"], 1.0) * float(s["ratio"])
    return out


def adjust(dec: dict, mon: dict | None = None, opt: dict | None = None, splits: list[dict] | None = None, *,
           until: str) -> dict[str, float]:
    """Put the price levels of split instruments into the share units in force on `until`, in place. Returns
    {symbol: ratio} applied.

    Option ideas on a split underlying are dropped: their strikes, premiums and contract size all changed."""
    applied = ratios(splits or [], dec["as_of"], until)
    if not applied:
        return {}
    for c in dec["calls"]:
        k = applied.get(c["symbol"])
        if not k:
            continue
        for key in PRICE_KEYS:
            if c.get(key) is not None:
                c[key] = c[key] / k
        if c.get("entry"):
            c["entry"] = [v / k for v in c["entry"]]
        for key, v in (c.get("income_call") or {}).items():
            if key.startswith("price_for_") and v is not None:
                c["income_call"][key] = v / k
        c["split"] = {"ratio": k, "dates": sorted(s["date"] for s in splits
                                                  if s["symbol"] == c["symbol"] and _applies(s, dec["as_of"], until))}
    if mon:
        for sym, k in applied.items():
            m = mon.get("metrics", {}).get(sym)
            if m and m.get("last") is not None:
                m["last"] = m["last"] / k
        for v in (mon.get("markets") or {}).values():
            pm, k = v.get("proxy_metrics") or {}, applied.get(v.get("proxy"))
            if k and pm.get("last") is not None:
                pm["last"] = pm["last"] / k
    if opt and opt.get("ideas"):
        opt["ideas"] = [i for i in opt["ideas"] if i["symbol"] not in applied]
    return applied
