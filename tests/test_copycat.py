import importlib.util
import json
import pathlib

from global_investment_research import cli, copycat

ROOT = pathlib.Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("f13_fetch", ROOT / "scripts" / "f13_fetch.py")
f13_fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f13_fetch)

TABLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<informationTable xmlns="http://www.sec.gov/edgar/document/thirteenf/informationtable">
  <infoTable><nameOfIssuer>APPLE INC</nameOfIssuer><titleOfClass>COM</titleOfClass><cusip>037833100</cusip>
    <value>1000</value><shrsOrPrnAmt><sshPrnamt>10</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
    <investmentDiscretion>DFND</investmentDiscretion></infoTable>
  <infoTable><nameOfIssuer>APPLE INC</nameOfIssuer><titleOfClass>COM</titleOfClass><cusip>037833100</cusip>
    <value>500</value><shrsOrPrnAmt><sshPrnamt>5</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
    <investmentDiscretion>OTR</investmentDiscretion></infoTable>
  <infoTable><nameOfIssuer>APPLE INC</nameOfIssuer><titleOfClass>COM</titleOfClass><cusip>037833100</cusip>
    <value>70</value><shrsOrPrnAmt><sshPrnamt>3</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
    <putCall>PUT</putCall></infoTable>
</informationTable>"""


def row(cusip, shares, value=0, issuer="X", put_call=None):
    return {"issuer": issuer, "class": "COM", "cusip": cusip, "value": value, "shares": shares,
            "share_type": "SH", "put_call": put_call}


def test_parse_keeps_values_as_filed_and_aggregate_merges_sub_managers_but_not_options():
    rows = copycat.parse_information_table(TABLE)
    assert [(r["shares"], r["value"], r["put_call"]) for r in rows] == [(10, 1000, None), (5, 500, None), (3, 70, "Put")]
    agg = copycat.aggregate(rows)
    assert agg[("037833100", "SH", None)]["shares"] == 15 and agg[("037833100", "SH", None)]["value"] == 1500
    assert agg[("037833100", "SH", "Put")]["shares"] == 3          # a put is never netted against the stock


def test_parse_rejects_a_document_that_is_not_an_information_table():
    import pytest
    with pytest.raises(ValueError):
        copycat.parse_information_table(b"<edgarSubmission/>")


def test_diff_classifies_new_added_trimmed_exited_and_drops_unchanged():
    prev = [row("A", 100), row("B", 100), row("C", 100), row("D", 100)]
    cur = [row("A", 150), row("B", 40), row("D", 100), row("E", 10)]
    got = {c["cusip"]: (c["status"], c["change_pct"]) for c in copycat.diff(prev, cur)}
    assert got == {"A": ("added", 50.0), "B": ("trimmed", -60.0), "C": ("exited", -100.0), "E": ("new", None)}


def test_a_split_is_flagged_not_counted_as_buying_while_a_real_add_at_a_steady_price_is():
    prev = [row("NV", 100, value=10_000), row("AA", 100, value=10_000)]
    cur = [row("NV", 1_000, value=10_500),        # 10-for-1 split: shares x10, value per share /10
           row("AA", 150, value=16_000)]           # real add: price per share up ~7%
    got = {c["cusip"]: c["status"] for c in copycat.diff(prev, cur)}
    assert got == {"NV": "split?", "AA": "added"}


def test_amendments_on_either_quarter_are_reported():
    doc = {"cik": 1, "manager": "M", "quarters": [
        {"period": "2026-06-30", "filed": "2026-08-14", "holdings": [row("A", 1, 1)], "amendments": [{"accession": "x"}]},
        {"period": "2026-09-30", "filed": "2026-11-14", "holdings": [row("A", 2, 2)], "amendments": []}]}
    r = copycat.report(doc, {})
    assert r["amended"] is False and r["previous_amended"] is True
    assert "an amendment exists for 2026-06-30" in copycat.to_markdown([r])


def test_a_manager_failing_the_name_check_has_its_old_file_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(f13_fetch, "OUT_DIR", tmp_path)
    cfg = tmp_path / "m.json"
    cfg.write_text(json.dumps({"managers": [{"cik": 7, "label": "L", "expect": "RIGHT NAME"}]}))
    monkeypatch.setattr(f13_fetch, "CONFIG", cfg)
    (tmp_path / "7.json").write_text("{}")
    monkeypatch.setattr(f13_fetch.edgar_fetch, "user_agent", lambda: "ua")
    monkeypatch.setattr(f13_fetch, "fetch_fresh", lambda url, ua: json.dumps({"name": "WRONG LLC"}).encode())
    assert f13_fetch.main() == 1
    assert not (tmp_path / "7.json").exists()
    assert "skipped" in json.loads((tmp_path / "manifest.json").read_text())["problems"][0]


def test_report_ranks_by_value_moved_states_the_lag_and_maps_desk_names():
    doc = {"cik": 1, "manager": "M", "quarters": [
        {"period": "2026-09-30", "filed": "2026-11-14", "holdings": [row("A", 1, 10), row("B", 1, 10)], "amendments": []},
        {"period": "2026-06-30", "filed": "2026-08-14", "holdings": [], "amendments": []}]}
    r = copycat.report(doc, {"B": "NVDA"})
    assert r["period"] == "2026-09-30" and r["previous_period"] == "2026-06-30"
    assert r["lag_days"] == 45 and r["counts"]["new"] == 2
    assert [c["desk_symbol"] for c in r["desk_hits"]] == ["NVDA"]
    assert r["unmapped_shown"] == [("A", "X")]
    assert "NVDA new" in copycat.to_markdown([r])


def test_pick_filings_takes_latest_original_per_period_and_lists_amendments_separately():
    recent = {"form": ["13F-HR", "13F-HR/A", "13F-HR", "13F-HR", "10-K", "13F-HR"],
              "accessionNumber": ["a1", "a2", "a3", "a4", "a5", "a6"],
              "filingDate": ["2026-11-14", "2026-11-20", "2026-08-14", "2026-08-20", "2026-03-01", "2026-05-15"],
              "reportDate": ["2026-09-30", "2026-09-30", "2026-06-30", "2026-06-30", "2025-12-31", "2026-03-31"]}
    got = f13_fetch.pick_filings(recent)
    assert [(q["period"], q["accession"]) for q in got] == [("2026-06-30", "a4"), ("2026-09-30", "a1")]
    assert got[1]["amendments"] == [{"accession": "a2", "filed": "2026-11-20"}]


def test_a_cik_whose_sec_name_does_not_match_is_refused():
    assert f13_fetch.name_matches("BERKSHIRE HATHAWAY INC", "Berkshire Hathaway")
    assert not f13_fetch.name_matches("SOMEONE ELSE LLC", "BERKSHIRE HATHAWAY")
    assert not f13_fetch.name_matches(None, "BERKSHIRE HATHAWAY")


def test_managers_config_is_well_formed():
    managers = json.loads((ROOT / "config" / "13f-managers.json").read_text())["managers"]
    assert managers and len({m["cik"] for m in managers}) == len(managers)
    assert all(isinstance(m["cik"], int) and m["expect"] and m["label"] for m in managers)


def test_cli_writes_report_and_fails_when_there_is_nothing_to_compare(tmp_path, capsys):
    holdings = tmp_path / "h"
    holdings.mkdir()
    mp = tmp_path / "map.json"
    mp.write_text(json.dumps({"map": {}}))
    assert cli.main(["copycat", "--holdings", str(holdings), "--map", str(mp)]) == 1
    (holdings / "1.json").write_text(json.dumps({"cik": 1, "manager": "M", "quarters": [
        {"period": "2026-06-30", "filed": "2026-08-14", "holdings": [row("A", 1)]},
        {"period": "2026-09-30", "filed": "2026-11-14", "holdings": [row("A", 2)]}]}))
    out = tmp_path / "o"
    assert cli.main(["copycat", "--holdings", str(holdings), "--map", str(mp), "--out", str(out)]) == 0
    assert json.loads((out / "copycat.json").read_text())[0]["counts"]["added"] == 1
    assert "## M (CIK 1)" in (out / "copycat.md").read_text()
