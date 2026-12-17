import json
from pathlib import Path

from global_investment_research import alerts, app_data, data, splits

ROOT = Path(__file__).resolve().parents[1]
REP, SNAP = ROOT / "reports/2026-10-11", ROOT / "data/snapshots/2026-10-11"
SOXX = [{"symbol": "SOXX", "date": "2026-11-05", "ratio": 3.0}]


def _dec():
    return {"as_of": "2026-10-09", "calls": [
        {"symbol": "SOXX", "stance": "Accumulate", "last": 559.4, "entry": [542.334, 559.4], "stop": 455.4778, "trigger": None,
         "stop_distance": 0.228, "size": 0.02, "vol": 0.38, "income_call": {"price_for_6pct": 30.0, "stance": "Hold"}},
        {"symbol": "SPY", "stance": "Hold", "last": 700.0, "entry": None, "stop": 650.0, "trigger": None}]}


def test_only_splits_after_the_levels_date_apply_and_they_compound():
    many = SOXX + [{"symbol": "SOXX", "date": "2026-12-01", "ratio": 2.0}, {"symbol": "SPY", "date": "2026-10-09", "ratio": 10.0}]
    assert splits.ratios(many, "2026-10-09", "2026-12-16") == {"SOXX": 6.0}   # a split on the levels date is already in them
    assert splits.ratios(many, "2026-11-06", "2026-12-16") == {"SOXX": 2.0}
    assert splits.ratios(many, "2026-12-18", "2026-12-21") == {}               # the next weekly refresh needs no adjustment
    assert splits.ratios(many, "2026-10-09", "2026-11-04") == {}               # a session before the split is in old units
    assert splits.ratios(many, "2026-10-09", "2026-11-05") == {"SOXX": 3.0}   # the split day itself trades in new units


def test_adjust_moves_every_price_level_and_nothing_else():
    dec = _dec()
    mon = {"metrics": {"SOXX": {"last": 559.4, "vol": 0.38}, "SPY": {"last": 700.0}},
           "markets": {"Chips": {"proxy": "SOXX", "proxy_metrics": {"last": 559.4, "ret_3m": 0.1}}}}
    opt = {"ideas": [{"symbol": "SOXX", "underlying": 559.4}, {"symbol": "SPY", "underlying": 700.0}]}
    assert splits.adjust(dec, mon, opt, SOXX, until="2026-12-16") == {"SOXX": 3.0}
    soxx, spy = dec["calls"]
    assert soxx["last"] == 559.4 / 3 and soxx["stop"] == 455.4778 / 3 and soxx["entry"] == [542.334 / 3, 559.4 / 3]
    assert soxx["trigger"] is None and soxx["stop_distance"] == 0.228 and soxx["size"] == 0.02 and soxx["vol"] == 0.38
    assert soxx["income_call"] == {"price_for_6pct": 10.0, "stance": "Hold"}
    assert soxx["split"] == {"ratio": 3.0, "dates": ["2026-11-05"]}
    assert spy == _dec()["calls"][1]                                 # an instrument that did not split is untouched
    assert mon["metrics"]["SOXX"] == {"last": 559.4 / 3, "vol": 0.38} and mon["metrics"]["SPY"]["last"] == 700.0
    assert mon["markets"]["Chips"]["proxy_metrics"] == {"last": 559.4 / 3, "ret_3m": 0.1}
    assert [i["symbol"] for i in opt["ideas"]] == ["SPY"]            # pre-split option terms are not shown as live


def test_adjust_is_a_no_op_once_the_levels_postdate_the_split():
    dec = _dec() | {"as_of": "2026-12-18"}
    assert splits.adjust(dec, None, None, SOXX, until="2026-12-21") == {} and dec["calls"] == _dec()["calls"]


def test_alerts_compare_a_post_split_quote_with_post_split_levels():
    mon = {"metrics": {"SOXX": {"last": 559.4, "vol": 0.38}}}
    pulse = {"retrieved_at_utc": "2026-12-17T15:00:00Z", "quotes": [{"symbol": "SOXX", "last": 160.0, "prior_close": 159.0}]}
    raw = alerts.evaluate(pulse, _dec(), mon)
    assert any(a["rule"] == "Exit level breached" for a in raw)       # the false alarm this module removes
    dec = _dec()
    splits.adjust(dec, mon, None, SOXX, until=pulse["retrieved_at_utc"][:10])
    assert not any(a["rule"] == "Exit level breached" for a in alerts.evaluate(pulse, dec, mon))
    pulse["quotes"][0]["last"] = 136.84                               # below the adjusted exit 151.83: a real breach
    assert any(a["rule"] == "Exit level breached" for a in alerts.evaluate(pulse, dec, mon))


def test_app_data_shows_split_levels_and_history_in_the_new_units(tmp_path):
    u = data.load_universe()
    plain = app_data.build(REP, SNAP, u)
    adj = app_data.build(REP, SNAP, u, splits=SOXX)                  # no daily file: priced today, after the split
    # a session the day before the split is rebuilt in the old units: 450.41 is a real breach of the 455.48 exit
    before = tmp_path / "2026-11-04.json"
    before.write_text(json.dumps({"session_date": "2026-11-04", "closes": {
        "SOXX": {"close": 450.41, "prior_close": 470.0, "bar_time": "2026-11-04T14:30:00Z"}}}))
    old = app_data.build(REP, SNAP, u, daily=before, splits=SOXX)
    soxx = next(c for c in old["calls"] if c["symbol"] == "SOXX")
    assert "split" not in soxx and soxx["stop"] > 450.41 and old["daily"]["check"] == []
    assert {"symbol": "SOXX", "rule": "exit"}.items() <= old["daily"]["exceptions"][0].items()
    # the first session after it is in the new units
    after = tmp_path / "2026-11-05.json"
    after.write_text(json.dumps({"session_date": "2026-11-05", "closes": {
        "SOXX": {"close": 150.0, "prior_close": 150.14, "bar_time": "2026-11-05T14:30:00Z"}}}))
    new = app_data.build(REP, SNAP, u, daily=after, splits=SOXX)
    assert next(c for c in new["calls"] if c["symbol"] == "SOXX")["split"]["ratio"] == 3.0 and new["daily"]["check"] == []
    a, b = (next(c for c in r["calls"] if c["symbol"] == "SOXX") for r in (plain, adj))
    assert "split" not in a and b["split"]["ratio"] == 3.0
    assert b["last"] == a["last"] / 3 and b["stop"] == a["stop"] / 3 and b["spark"] == [v / 3 for v in a["spark"]]
    others = lambda r: [c for c in r["calls"] if c["symbol"] != "SOXX"]
    assert others(plain) == others(adj)


def test_config_names_universe_instruments_with_dated_evidence():
    import datetime as dt
    cfg = splits.load(ROOT / "config" / "splits.json")
    known = {i["symbol"] for i in data.load_universe()["instruments"]}
    assert cfg and all(s["symbol"] in known and s["ratio"] > 0 and s["source"] for s in cfg)
    assert all(dt.date.fromisoformat(s["date"]) for s in cfg)
    assert splits.load(ROOT / "config" / "no-such-file.json") == []
