"""Keep the long weekly history current.

The backtest and the stress test read data/history/weekly_long. It was fetched once and then stood still, so both
fell behind the weekly snapshots. Each week's completed bars are appended here, but only after every bar the two
series share has been compared: a history that no longer lines up with the new data is left alone and reported."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import data

# IBKR restates old weekly closes in the last digit (largest seen: 24.99 to 25.00, 0.04%). Anything larger is a break.
REVISION_TOLERANCE = 0.001
RATES_FILE = "rates.json"


def _week_end(t: str) -> pd.Timestamp:
    return pd.Timestamp(t[:10]).to_period("W-FRI").end_time.normalize()


def extend_row(row: dict, times: list, closes: list, cut: pd.Timestamp | None) -> dict:
    """Append to one stored row the bars of (times, closes) for weeks after its last stored week that had finished
    by `cut`. The row is changed only when the returned status is 'extended'."""
    old_t, old_c = row["weekly"]["time"], row["weekly"]["close"]
    # Compare week by week, as the loader lines bars up: IBKR can stamp one week on different days in two requests,
    # and a glued chart can hold a part-week bar and then the bar that closes the same week (the later one counts).
    stored = {_week_end(t): (t, c) for t, c in zip(old_t, old_c)}
    incoming = {_week_end(t): c for t, c in zip(times, closes)}
    overlap = [(stored[w][0], stored[w][1], c) for w, c in sorted(incoming.items()) if w in stored]
    if not overlap:
        return {"status": "refused", "reason": "no bar in common with the stored history, so nothing to check against"}
    bad = [(t, s, c) for t, s, c in overlap if abs(c / s - 1) > REVISION_TOLERANCE]
    if bad:
        ratios = [c / s for _, s, c in overlap]
        if all(abs(r / ratios[0] - 1) < 1e-4 for r in ratios):
            return {"status": "refused", "reason": f"every overlapping close is {ratios[0]:.4g} times the stored one: "
                                                   "a split or unit change; fetch the full history again"}
        t, s, c = bad[0]
        return {"status": "refused", "reason": f"{len(bad)} of {len(overlap)} overlapping closes differ by more than "
                                               f"{REVISION_TOLERANCE:.1%}, first {t[:10]}: stored {s}, new {c}"}
    revised = [(t[:10], s, c) for t, s, c in overlap if s != c]
    last_week = _week_end(old_t[-1])
    new = [(t, c) for t, c in zip(times, closes)
           if _week_end(t) > last_week and (cut is None or _week_end(t) <= cut)]
    if not new:
        return {"status": "current", "overlap": len(overlap), "revised": revised}
    row["weekly"]["time"] = old_t + [t for t, _ in new]
    row["weekly"]["close"] = old_c + [c for _, c in new]
    return {"status": "extended", "added": len(new), "to": new[-1][0][:10], "overlap": len(overlap), "revised": revised}


def _require_intact(directory: Path) -> None:
    """A folder that no longer matches its manifest is neither read nor extended: sealing it again afterwards would
    make the change look verified. A folder without a manifest passes, as it does in the loader."""
    check = data.snapshot_integrity(directory)
    if check["status"] == "failed":
        raise ValueError(f"{directory}: integrity check failed: " + "; ".join(check["problems"]))


def _apply(path: Path, bars: dict, retrieved_at: str | None, origin: str) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not retrieved_at:
        # without it the week still trading cannot be told apart, and the loader would cut the new bars off again
        return {r["symbol"]: {"status": "refused", "reason": f"{origin} has no retrieved_at_utc"} for r in doc["instruments"]}
    cut = data.last_finished_week(retrieved_at)
    out, changed = {}, False
    for row in doc["instruments"]:
        sym = row["symbol"]
        if sym not in bars:
            out[sym] = {"status": "refused", "reason": f"not in {origin}"}
            continue
        res = extend_row(row, *bars[sym], cut)
        if res["status"] == "extended":
            row["note"] = (row.get("note") or "") + (f"; extended with {res['added']} weekly bars to {res['to']} from "
                                                     f"{origin} ({res['overlap']} overlapping bars checked)")
            changed = True
        out[sym] = res
    if changed:
        doc["retrieved_at_utc"] = retrieved_at
        path.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return out


def extend(history_dir: str | Path, snapshot_dir: str | Path | None = None, rates_bars: str | Path | None = None,
           retrieved_at: str | None = None) -> dict:
    """Append the snapshot's completed weekly bars to every instrument group of the history directory and, when
    `rates_bars` is given, the bars of that scratch file ({"s": symbol, "t": [times], "c": [closes]} lines,
    retrieved at `retrieved_at`) to rates.json. Both folders are checked against their manifests before anything is
    written. Returns {symbol: result}. Changed files are rewritten, so write the manifest again afterwards."""
    history_dir = Path(history_dir)
    _require_intact(history_dir)
    out = {}
    if snapshot_dir is not None:
        snapshot_dir = Path(snapshot_dir)
        _require_intact(snapshot_dir)
        for f in data.snapshot_files(history_dir):
            src = snapshot_dir / f.name
            origin = f"snapshot {snapshot_dir.name}"
            if not src.exists():
                rows = json.loads(f.read_text(encoding="utf-8"))["instruments"]
                out.update({r["symbol"]: {"status": "refused", "reason": f"no {f.name} in {origin}"} for r in rows})
                continue
            snap = json.loads(src.read_text(encoding="utf-8"))
            bars = {r["symbol"]: (r["weekly"]["time"], r["weekly"]["close"]) for r in snap.get("instruments") or []
                    if r.get("weekly")}
            out.update(_apply(f, bars, snap.get("retrieved_at_utc"), origin))
    if rates_bars is not None:
        bars = {}
        for line in Path(rates_bars).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                bars[r["s"]] = (r["t"], r["c"])
        out.update(_apply(history_dir / RATES_FILE, bars, retrieved_at, f"IBKR weekly bars retrieved {retrieved_at}"))
    return out


def extend_rates(history_dir: str | Path, bars_file: str | Path, retrieved_at: str) -> dict:
    """rates.json alone, from a scratch file of bars."""
    return extend(history_dir, None, bars_file, retrieved_at)


def summary(results: dict) -> str:
    by = {}
    for sym, r in results.items():
        by.setdefault(r["status"], []).append(sym)
    lines = [f"extended {len(by.get('extended', []))}, already current {len(by.get('current', []))}, "
             f"refused {len(by.get('refused', []))}"]
    for sym in by.get("refused", []):
        lines.append(f"  REFUSED {sym}: {results[sym]['reason']}")
    for sym, r in results.items():
        if r.get("revised"):
            t, s, c = r["revised"][0]
            lines.append(f"  revised by IBKR, stored bar kept: {sym} {len(r['revised'])} bars, e.g. {t} {s} -> {c}")
    return "\n".join(lines)
