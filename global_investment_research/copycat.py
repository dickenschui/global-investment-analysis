"""13F copycat: what large managers started, added to, trimmed and sold out of, quarter on quarter.

Reads the files scripts/f13_fetch.py writes (data/holdings/13f/<cik>.json). Read-only: it reports
changes in filed holdings, it never suggests an order. Changes are measured in shares (or principal
for PRN rows), which are comparable across quarters; reported value is shown as filed.

A 13F is due 45 days after quarter end, so every change here is already 45 or more days old. Each
report states that lag.
"""
from __future__ import annotations

import datetime as dt
import json
import xml.etree.ElementTree as ET
from pathlib import Path

STATUSES = ("new", "added", "trimmed", "exited", "split?")
# A share count that changed while the value per share (value / shares, as filed) moved by more than this factor
# is more likely a split or reverse split than a trade; it is listed as "split?" and never counted as buying or selling.
SPLIT_PRICE_FACTOR = 1.6


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(node: ET.Element, name: str) -> ET.Element | None:
    for c in node:
        if _local(c.tag) == name:
            return c
    return None


def _text(node: ET.Element, *path: str) -> str | None:
    for name in path:
        node = _child(node, name) if node is not None else None
    return node.text.strip() if node is not None and node.text else None


def parse_information_table(xml_bytes: bytes) -> list[dict]:
    """Rows of a 13F information table, values copied as filed (namespace-agnostic)."""
    root = ET.fromstring(xml_bytes)
    if _local(root.tag) != "informationTable":
        raise ValueError(f"not a 13F information table (root element {_local(root.tag)!r})")
    rows = []
    for it in root:
        if _local(it.tag) != "infoTable":
            continue
        rows.append({
            "issuer": _text(it, "nameOfIssuer"),
            "class": _text(it, "titleOfClass"),
            "cusip": (_text(it, "cusip") or "").upper(),
            "value": int(_text(it, "value") or 0),
            "shares": int(_text(it, "shrsOrPrnAmt", "sshPrnamt") or 0),
            "share_type": _text(it, "shrsOrPrnAmt", "sshPrnamtType") or "SH",
            "put_call": (_text(it, "putCall") or "").title() or None,
        })
    return rows


def aggregate(rows: list[dict]) -> dict[tuple, dict]:
    """One line per (CUSIP, share type, put/call): managers split a holding across sub-managers."""
    out: dict[tuple, dict] = {}
    for r in rows:
        key = (r["cusip"], r["share_type"], r["put_call"])
        a = out.setdefault(key, {"cusip": r["cusip"], "issuer": r["issuer"], "class": r["class"],
                                 "share_type": r["share_type"], "put_call": r["put_call"], "shares": 0, "value": 0})
        a["shares"] += r["shares"]
        a["value"] += r["value"]
    return out


def diff(previous: list[dict], current: list[dict]) -> list[dict]:
    """Classify every position as new, added, trimmed or exited (unchanged lines are dropped)."""
    prev, cur = aggregate(previous), aggregate(current)
    changes = []
    for key in sorted(set(prev) | set(cur), key=lambda k: (k[0], k[1], k[2] or "")):
        p, c = prev.get(key), cur.get(key)
        before, after = (p["shares"] if p else 0), (c["shares"] if c else 0)
        if before == after:
            continue
        status = "new" if before == 0 else "exited" if after == 0 else "added" if after > before else "trimmed"
        if status in ("added", "trimmed") and p["value"] > 0 and c["value"] > 0:
            price_ratio = (c["value"] / after) / (p["value"] / before)
            if price_ratio >= SPLIT_PRICE_FACTOR or price_ratio <= 1 / SPLIT_PRICE_FACTOR:
                status = "split?"
        ref = c or p
        changes.append({"cusip": ref["cusip"], "issuer": ref["issuer"], "class": ref["class"],
                        "share_type": ref["share_type"], "put_call": ref["put_call"], "status": status,
                        "shares_before": before, "shares_after": after,
                        "change_pct": None if before == 0 else round((after - before) / before * 100, 1),
                        "value_before": p["value"] if p else 0, "value_after": c["value"] if c else 0})
    return changes


def lag_days(period: str, filed: str) -> int:
    return (dt.date.fromisoformat(filed) - dt.date.fromisoformat(period)).days


def report(doc: dict, cusip_map: dict[str, str], top: int = 10) -> dict:
    """Changes between a manager's two latest quarters, ranked by the value that moved."""
    quarters = sorted(doc["quarters"], key=lambda q: q["period"])
    if len(quarters) < 2:
        return {"manager": doc["manager"], "cik": doc["cik"], "error": "fewer than two quarters on file"}
    prev, cur = quarters[-2], quarters[-1]
    changes = diff(prev["holdings"], cur["holdings"])
    for ch in changes:
        ch["desk_symbol"] = cusip_map.get(ch["cusip"])
        ch["value_moved"] = abs(ch["value_after"] - ch["value_before"])
    by_status = {s: sorted((c for c in changes if c["status"] == s), key=lambda c: -c["value_moved"])[:top]
                 for s in STATUSES}
    shown = [c for s in STATUSES for c in by_status[s]]
    return {"manager": doc["manager"], "cik": doc["cik"],
            "period": cur["period"], "previous_period": prev["period"], "filed": cur["filed"],
            "lag_days": lag_days(cur["period"], cur["filed"]),
            "amended": bool(cur.get("amendments")),
            "previous_amended": bool(prev.get("amendments")),
            "counts": {s: sum(c["status"] == s for c in changes) for s in STATUSES},
            "changes": by_status,
            "desk_hits": [c for c in changes if c["desk_symbol"]],
            "unmapped_shown": sorted({(c["cusip"], c["issuer"]) for c in shown if not c["desk_symbol"]})}


def _fmt_shares(n: int) -> str:
    return f"{n:,}"


def to_markdown(reports: list[dict]) -> str:
    lines = ["# 13F copycat", "",
             "Changes in filed holdings, quarter on quarter, in shares. Read-only: a record of what managers "
             "reported, already 45+ days old when filed. Not a signal until it passes the adoption test.", ""]
    for r in reports:
        lines.append(f"## {r['manager']} (CIK {r['cik']})")
        if r.get("error"):
            lines += [f"- {r['error']}", ""]
            continue
        amended = "".join(
            f" · an amendment exists for {q}, check it" for q, flag in
            ((r["period"], r["amended"]), (r["previous_period"], r.get("previous_amended"))) if flag)
        lines.append(f"Quarter to {r['period']} vs {r['previous_period']} · filed {r['filed']} "
                     f"({r['lag_days']} days after quarter end){amended}")
        lines.append("Counts: " + ", ".join(f"{s} {r['counts'][s]}" for s in STATUSES))
        if r["desk_hits"]:
            lines.append("Desk names: " + "; ".join(
                f"{c['desk_symbol']} {c['status']} {_fmt_shares(c['shares_before'])} → {_fmt_shares(c['shares_after'])}"
                + (f" ({c['put_call']})" if c["put_call"] else "") for c in r["desk_hits"]))
        lines.append("")
        lines.append("| Status | Issuer | CUSIP | Shares before | Shares after | Change | Value after (as filed) |")
        lines.append("|---|---|---|---:|---:|---:|---:|")
        for s in STATUSES:
            for c in r["changes"][s]:
                name = c["issuer"] + (f" ({c['put_call']})" if c["put_call"] else "")
                if c["desk_symbol"]:
                    name += f" · {c['desk_symbol']}"
                pct = "" if c["change_pct"] is None else f"{c['change_pct']:+.1f}%"
                lines.append(f"| {s} | {name} | {c['cusip']} | {_fmt_shares(c['shares_before'])} | "
                             f"{_fmt_shares(c['shares_after'])} | {pct} | {c['value_after']:,} |")
        if r["unmapped_shown"]:
            lines.append("")
            lines.append("Not in config/13f-cusip-map.json: " + "; ".join(f"{u[1]} {u[0]}" for u in r["unmapped_shown"]))
        lines.append("")
    return "\n".join(lines)


def run(holdings_dir: str | Path, map_path: str | Path, top: int = 10) -> list[dict]:
    cusip_map = {k.upper(): v for k, v in json.loads(Path(map_path).read_text())["map"].items()}
    files = sorted(p for p in Path(holdings_dir).glob("*.json") if p.name != "manifest.json")
    return [report(json.loads(p.read_text()), cusip_map, top) for p in files]
