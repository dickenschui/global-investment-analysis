import json

import pandas as pd
import pytest

from global_investment_research import data

UNIVERSE = {"instruments": [{"symbol": "SPY", "name": "S&P 500 ETF", "group": "us_equity", "market": "US", "kind": "index_proxy"}]}
BARS = {"time": ["2026-11-30T00:00:00Z", "2026-12-07T00:00:00Z", "2026-12-14T00:00:00Z"], "close": [700.0, 697.46, 696.15]}


def _snapshot(tmp_path, retrieved):
    payload = {"group": "us_equity", "source": "test", "instruments": [{"symbol": "SPY", "status": "ok", "weekly": BARS}]}
    if retrieved:
        payload["retrieved_at_utc"] = retrieved
    d = tmp_path / (retrieved or "none").replace(":", "")
    d.mkdir()
    (d / "us_equity.json").write_text(json.dumps(payload))
    return data.load_ibkr_snapshot(d, UNIVERSE)


@pytest.mark.parametrize("retrieved, last_week, dropped", [
    ("2026-12-17T10:00:00Z", "2026-12-11", "2026-12-18"),     # Thursday: the week of 14 Dec is still forming
    ("2026-12-18T20:59:00Z", "2026-12-11", "2026-12-18"),     # Friday before the New York close
    ("2026-12-18T21:00:00Z", "2026-12-18", None),             # Friday at the close: the week is done
    ("2026-12-19T07:58:00Z", "2026-12-18", None),             # the scheduled Saturday run
    ("2026-12-21T09:00:00Z", "2026-12-18", None),             # the Monday after, before any new bar exists
    (None, "2026-12-18", None),                                # retrieval time unknown: loaded as before
])
def test_a_week_still_trading_when_collected_is_not_a_weekly_close(tmp_path, retrieved, last_week, dropped):
    prices, meta = _snapshot(tmp_path, retrieved)
    assert prices.index.max().date().isoformat() == last_week
    assert meta["SPY"].get("unfinished_week") == dropped
    assert prices["SPY"].iloc[-1] == (696.15 if dropped is None else 697.46)


def test_last_finished_week_is_the_friday_already_closed():
    assert data.last_finished_week("2026-10-11T10:44:11Z") == pd.Timestamp("2026-10-09")     # a Sunday collection
    assert data.last_finished_week("2026-12-17T10:00:00+00:00") == pd.Timestamp("2026-12-11")
    assert data.last_finished_week(None) is None
