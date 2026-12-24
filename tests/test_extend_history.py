import json

import pandas as pd
import pytest

from global_investment_research import data, history, integrity

UNIVERSE = {"instruments": [{"symbol": "SPY", "name": "S&P 500 ETF", "group": "us_equity", "market": "US", "kind": "index_proxy"}]}
OLD_T = ["2026-09-21T00:00:00Z", "2026-09-28T00:00:00Z", "2026-10-05T00:00:00Z"]
OLD_C = [760.0, 769.64, 778.57]
NEW_T = OLD_T + ["2026-12-07T00:00:00Z", "2026-12-14T00:00:00Z", "2026-12-21T00:00:00Z"]
NEW_C = OLD_C + [705.29, 680.59, 690.0]
SATURDAY = "2026-12-19T07:58:00Z"          # the week to 18 December is finished; the bar dated 21 December is not


def _dirs(tmp_path, new_c=NEW_C, new_t=NEW_T, retrieved=SATURDAY):
    hist, snap = tmp_path / "weekly_long", tmp_path / "2026-12-20"
    hist.mkdir()
    snap.mkdir()
    (hist / "us_equity.json").write_text(json.dumps({"group": "us_equity", "source": "test",
        "retrieved_at_utc": "2026-10-11T17:21:27Z",
        "instruments": [{"symbol": "SPY", "status": "ok", "note": "first fetch",
                         "weekly": {"time": list(OLD_T), "close": list(OLD_C)}}]}))
    payload = {"group": "us_equity", "source": "test",
               "instruments": [{"symbol": "SPY", "status": "ok", "weekly": {"time": new_t, "close": new_c}}]}
    if retrieved:
        payload["retrieved_at_utc"] = retrieved
    (snap / "us_equity.json").write_text(json.dumps(payload))
    return hist, snap


def _stored(hist):
    row = json.loads((hist / "us_equity.json").read_text())["instruments"][0]
    return row["weekly"]["time"], row["weekly"]["close"], row["note"]


def test_completed_bars_are_appended_once_the_overlap_matches(tmp_path):
    hist, snap = _dirs(tmp_path)
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "extended" and res["added"] == 2 and res["to"] == "2026-12-14" and res["overlap"] == 3
    t, c, note = _stored(hist)
    assert t == NEW_T[:5] and c == NEW_C[:5]            # the bar for the week still trading is left out
    assert "first fetch" in note and "2026-12-20" in note
    # the loader must see the new weeks: the file's retrieval time moves with the data
    prices, _ = data.load_ibkr_snapshot(hist, UNIVERSE)
    assert prices.index[-1] == pd.Timestamp("2026-12-18") and prices["SPY"].iloc[-1] == 680.59
    # a second run adds nothing
    assert history.extend(hist, snap)["SPY"]["status"] == "current"
    assert _stored(hist)[0] == NEW_T[:5]


def test_a_split_or_unit_break_is_refused_and_named(tmp_path):
    hist, snap = _dirs(tmp_path, new_c=[c / 3 for c in OLD_C] + [235.1, 226.9, 230.0])
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "refused" and "split" in res["reason"]
    assert _stored(hist)[:2] == (OLD_T, OLD_C)          # nothing written


def test_an_overlap_that_does_not_match_is_refused(tmp_path):
    hist, snap = _dirs(tmp_path, new_c=[760.0, 769.64, 790.0, 705.29, 680.59, 690.0])
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "refused" and "2026-10-05" in res["reason"]
    assert _stored(hist)[:2] == (OLD_T, OLD_C)


def test_a_last_digit_revision_is_reported_and_the_stored_bar_kept(tmp_path):
    hist, snap = _dirs(tmp_path, new_c=[760.0, 769.64, 778.6, 705.29, 680.59, 690.0])
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "extended" and res["revised"] == [("2026-10-05", 778.57, 778.6)]
    assert _stored(hist)[1][:3] == OLD_C


def test_no_overlap_means_no_check_so_nothing_is_appended(tmp_path):
    hist, snap = _dirs(tmp_path, new_t=NEW_T[3:], new_c=NEW_C[3:])
    assert history.extend(hist, snap)["SPY"]["status"] == "refused"
    assert _stored(hist)[:2] == (OLD_T, OLD_C)


def test_a_snapshot_without_a_retrieval_time_is_refused(tmp_path):
    # without it the unfinished week cannot be told apart, and the loader would cut the new bars off again
    hist, snap = _dirs(tmp_path, retrieved=None)
    assert history.extend(hist, snap)["SPY"]["status"] == "refused"
    assert _stored(hist)[:2] == (OLD_T, OLD_C)


def test_a_bar_for_a_week_already_stored_under_another_date_is_not_added_twice(tmp_path):
    # IBKR can stamp the first bar of a short request mid-week: same week, different date
    hist, snap = _dirs(tmp_path, new_t=OLD_T[:2] + ["2026-10-07T00:00:00Z", "2026-12-14T00:00:00Z"],
                       new_c=OLD_C[:2] + [778.57, 680.59])
    res = history.extend(hist, snap)["SPY"]
    assert res["added"] == 1 and _stored(hist)[0] == OLD_T + ["2026-12-14T00:00:00Z"]


def test_rates_are_extended_from_a_bars_file(tmp_path):
    hist = tmp_path / "weekly_long"
    hist.mkdir()
    (hist / "rates.json").write_text(json.dumps({"group": "rates", "retrieved_at_utc": "2026-12-17T10:06:30Z",
        "instruments": [{"symbol": "IRX", "note": "", "weekly": {"time": list(OLD_T), "close": [41.53, 42.18, 42.45]}}]}))
    bars = tmp_path / "rates.jsonl"
    bars.write_text(json.dumps({"s": "IRX", "t": OLD_T[1:] + ["2026-12-14T00:00:00Z"], "c": [42.18, 42.45, 42.9]}) + "\n")
    res = history.extend_rates(hist, bars, SATURDAY)["IRX"]
    assert res["status"] == "extended" and res["added"] == 1
    doc = json.loads((hist / "rates.json").read_text())
    assert doc["instruments"][0]["weekly"]["close"][-1] == 42.9 and doc["retrieved_at_utc"] == SATURDAY


def test_a_shared_week_stamped_on_another_day_is_still_compared(tmp_path):
    # the same week under a different date must be checked, not skipped: here its close no longer matches
    hist, snap = _dirs(tmp_path, new_t=OLD_T[:2] + ["2026-10-07T00:00:00Z", "2026-12-14T00:00:00Z"],
                       new_c=OLD_C[:2] + [389.0, 340.0])
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "refused" and "2026-10-05" in res["reason"]
    assert _stored(hist)[:2] == (OLD_T, OLD_C)


def test_two_bars_in_one_week_use_the_later_one_as_the_loader_does(tmp_path):
    # a chart glued from two requests: a part-week bar, then the Friday bar that closes the same week
    hist, snap = _dirs(tmp_path, new_t=OLD_T[:2] + ["2026-10-05T00:00:00Z", "2026-10-09T00:00:00Z", "2026-12-14T00:00:00Z"],
                       new_c=OLD_C[:2] + [771.0, 778.57, 680.59])
    res = history.extend(hist, snap)["SPY"]
    assert res["status"] == "extended" and res["added"] == 1 and res["overlap"] == 3


@pytest.mark.parametrize("tampered", ["weekly_long", "2026-12-20"])
def test_a_folder_changed_since_it_was_sealed_is_not_extended_or_used(tmp_path, tampered):
    hist, snap = _dirs(tmp_path)
    integrity.write_manifest(hist)
    integrity.write_manifest(snap)
    target = tmp_path / tampered / "us_equity.json"
    target.write_text(target.read_text().replace("769.64", "769.65"))
    before = (hist / "us_equity.json").read_text()
    with pytest.raises(ValueError, match="integrity check failed"):
        history.extend(hist, snap)
    assert (hist / "us_equity.json").read_text() == before


def test_groups_and_rates_are_extended_in_one_checked_pass(tmp_path):
    # the rates are written after the group files have changed, so the folder is checked once, before any write
    hist, snap = _dirs(tmp_path)
    (hist / "rates.json").write_text(json.dumps({"group": "rates", "retrieved_at_utc": "2026-12-17T10:06:30Z",
        "instruments": [{"symbol": "IRX", "note": "", "weekly": {"time": list(OLD_T), "close": [41.53, 42.18, 42.45]}}]}))
    integrity.write_manifest(hist)
    bars = tmp_path / "rates.jsonl"
    bars.write_text(json.dumps({"s": "IRX", "t": OLD_T[1:] + ["2026-12-14T00:00:00Z"], "c": [42.18, 42.45, 42.9]}) + "\n")
    res = history.extend(hist, snap, rates_bars=bars, retrieved_at=SATURDAY)
    assert res["SPY"]["status"] == "extended" and res["IRX"]["status"] == "extended"
