#!/usr/bin/env python3
"""Fetch the two latest 13F-HR information tables for each manager in config/13f-managers.json.

Run this on your own computer: the SEC refuses requests from cloud runners (GitHub Actions and the
Claude container). Standard library only; same contact rule and pacing as scripts/edgar_fetch.py.

    EDGAR_CONTACT="Your Name you@example.com" python3 scripts/f13_fetch.py

What it writes (commit these, then run `global-research copycat`):
    data/holdings/13f/<cik>.json   the two latest quarters, every information-table row as filed
    data/holdings/13f/manifest.json  sha256 per file

Each CIK is checked against the SEC's own name for it ('expect' in the config); a mismatch is
skipped and reported, never loaded. Amendments (13F-HR/A) are listed on their quarter, not merged.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from global_investment_research.copycat import parse_information_table  # noqa: E402

_spec = importlib.util.spec_from_file_location("edgar_fetch", Path(__file__).with_name("edgar_fetch.py"))
edgar_fetch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(edgar_fetch)

CONFIG = ROOT / "config" / "13f-managers.json"
OUT_DIR = ROOT / "data" / "holdings" / "13f"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
INDEX_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"
FILE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{name}"
QUARTERS = 2


def fetch_fresh(url: str, ua: str) -> bytes:
    """The submissions list changes every filing, so it is never cached (archive files are)."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=60) as r:
        body = r.read()
    time.sleep(edgar_fetch.PACE_SECONDS)
    return body


def name_matches(sec_name: str, expect: str) -> bool:
    return expect.upper() in (sec_name or "").upper()


def pick_filings(recent: dict, quarters: int = QUARTERS) -> list[dict]:
    """The latest original 13F-HR for each of the newest `quarters` report periods, with any amendments."""
    rows = [dict(zip(recent.keys(), vals)) for vals in zip(*recent.values())]
    originals, amendments = {}, {}
    for r in rows:
        period = r.get("reportDate")
        if r.get("form") == "13F-HR" and period:
            if period not in originals or r["filingDate"] > originals[period]["filingDate"]:
                originals[period] = r
        elif r.get("form") == "13F-HR/A" and period:
            amendments.setdefault(period, []).append({"accession": r["accessionNumber"], "filed": r["filingDate"]})
    out = []
    for period in sorted(originals, reverse=True)[:quarters]:
        r = originals[period]
        out.append({"period": period, "filed": r["filingDate"], "accession": r["accessionNumber"],
                    "amendments": sorted(amendments.get(period, []), key=lambda a: a["filed"])})
    return sorted(out, key=lambda q: q["period"])


def information_table(cik: int, accession: str, ua: str) -> list[dict]:
    acc = accession.replace("-", "")
    items = json.loads(edgar_fetch.fetch(INDEX_URL.format(cik=cik, acc=acc), ua))["directory"]["item"]
    for name in sorted(i["name"] for i in items if i["name"].lower().endswith(".xml")):
        if name.lower() == "primary_doc.xml":
            continue
        body = edgar_fetch.fetch(FILE_URL.format(cik=cik, acc=acc, name=name), ua)
        try:
            return parse_information_table(body)
        except ValueError:
            continue
    raise RuntimeError(f"CIK {cik} {accession}: no information table XML in the filing index")


def main() -> int:
    ua = edgar_fetch.user_agent()
    managers = json.loads(CONFIG.read_text())["managers"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {"source": "SEC EDGAR 13F-HR information tables, values as filed", "retrieved_at_utc": now,
                "files": {}, "problems": []}
    for m in managers:
        sub = json.loads(fetch_fresh(SUBMISSIONS_URL.format(cik=m["cik"]), ua))
        if not name_matches(sub.get("name"), m["expect"]):
            stale = OUT_DIR / f"{m['cik']}.json"
            stale.unlink(missing_ok=True)      # never report a manager that failed this run's identity check
            manifest["problems"].append(f"CIK {m['cik']}: SEC name {sub.get('name')!r} does not contain {m['expect']!r}; "
                                        "skipped and any earlier file removed")
            continue
        quarters = pick_filings(sub["filings"]["recent"])
        for q in quarters:
            q["holdings"] = information_table(m["cik"], q["accession"], ua)
        doc = {"cik": m["cik"], "manager": sub["name"], "label": m["label"], "retrieved_at_utc": now, "quarters": quarters}
        text = json.dumps(doc, separators=(",", ":"), sort_keys=True)
        path = OUT_DIR / f"{m['cik']}.json"
        path.write_text(text)
        manifest["files"][path.name] = {"sha256": hashlib.sha256(text.encode()).hexdigest(),
                                        "periods": [q["period"] for q in quarters],
                                        "rows": [len(q["holdings"]) for q in quarters]}
        print(f"{m['label']:26} " + ", ".join(f"{q['period']} filed {q['filed']} ({len(q['holdings'])} rows)" for q in quarters))
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    for p in manifest["problems"]:
        print("PROBLEM:", p)
    print("Next: git add data/holdings/13f && git commit -m '13F holdings' && git push")
    return 1 if manifest["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
