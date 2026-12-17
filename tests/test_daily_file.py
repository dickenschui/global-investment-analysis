import json
from pathlib import Path

import pytest

from global_investment_research import daily_file
from global_investment_research.cli import main

ROOT = Path(__file__).resolve().parents[1]
REP, SNAP = ROOT / "reports/2026-10-11", ROOT / "data/snapshots/2026-10-11"
NOW = "2026-12-17T09:00:00Z"


def test_a_bar_belongs_to_the_session_it_trades_in():
    assert daily_file.session_of("2026-12-16T14:30:00Z") == "2026-12-16"      # US
    assert daily_file.session_of("2026-12-17T01:30:00Z") == "2026-12-17"      # Hong Kong
    assert daily_file.session_of("2026-12-15T22:15:00Z") == "2026-12-16"      # FX opens the evening before


def test_the_bar_for_the_session_is_used_not_the_latest_one():
    bars = {
        "LSEG": {"s": "LSEG", "t": ["2026-12-15T08:00:00Z", "2026-12-16T08:00:00Z", "2026-12-17T08:00:00Z"], "c": [104.96, 105.26, 104.8]},
        "SPY": {"s": "SPY", "t": ["2026-12-15T14:30:00Z", "2026-12-16T14:30:00Z"], "c": [688.57, 696.15]},
        "NEW": {"s": "NEW", "t": ["2026-12-16T14:30:00Z"], "c": [10.0]},
        "SHUT": {"s": "SHUT", "t": ["2026-12-14T01:30:00Z", "2026-12-15T01:30:00Z"], "c": [1.0, 1.1]}}
    doc = daily_file.build(bars, ["LSEG", "SPY", "NEW", "SHUT", "NONE"], "2026-12-16", retrieved_at_utc=NOW)
    assert doc["closes"]["LSEG"] == {"close": 105.26, "prior_close": 104.96, "bar_time": "2026-12-16T08:00:00Z"}  # not the forming 17 Dec bar
    assert doc["closes"]["SPY"]["close"] == 696.15 and doc["closes"]["NEW"]["prior_close"] is None
    assert doc["missing"] == {"SHUT": "no bar for 2026-12-16 (latest is 2026-12-15)", "NONE": "no bars returned"}
    assert "instruments" not in doc and "verified" not in doc
    asia = daily_file.build(bars, ["SHUT"], "2026-12-15", retrieved_at_utc=NOW, listed=True, verified={"SHUT": "checked"})
    assert asia["instruments"] == ["SHUT"] and asia["verified"] == {"SHUT": "checked"}
    # a null or zero close is not a price: it counts as missing, so the one-tenth gate measures usable closes
    holes = {"NUL": {"s": "NUL", "t": ["2026-12-15T14:30:00Z", "2026-12-16T14:30:00Z"], "c": [5.0, None]},
             "ZERO": {"s": "ZERO", "t": ["2026-12-16T14:30:00Z"], "c": [0]},
             "GAP": {"s": "GAP", "t": ["2026-12-15T14:30:00Z", "2026-12-16T14:30:00Z"], "c": [None, 7.0]}}
    thin = daily_file.build(holes, ["NUL", "ZERO", "GAP"], "2026-12-16", retrieved_at_utc=NOW)
    assert thin["closes"] == {"GAP": {"close": 7.0, "prior_close": None, "bar_time": "2026-12-16T14:30:00Z"}}
    assert thin["missing"] == {"NUL": "no usable close for 2026-12-16 (got None)", "ZERO": "no usable close for 2026-12-16 (got 0)"}
    assert daily_file.too_many_missing(thin, ["NUL", "ZERO", "GAP"])
    with pytest.raises(ValueError):                                   # evidence for a name that has no close is a mistake
        daily_file.build(bars, ["SPY"], "2026-12-16", retrieved_at_utc=NOW, verified={"NVDA": "checked"})


def test_saved_bars_survive_a_restart_and_a_retry_replaces_the_first_reply(tmp_path):
    f = tmp_path / "bars.jsonl"
    f.write_text('{"s":"SPY","t":["2026-12-16T14:30:00Z"],"c":[1.0]}\n\n'
                 '{"s":"SPY","t":["2026-12-15T14:30:00Z","2026-12-16T14:30:00Z"],"c":[688.57,696.15]}\n'
                 '{"s":"BAD","t":["2026-12-16T14:30:00Z"],"c":[]}\n'
                 '{"s":"QQQ","t":["2026-12-16T14:3')                  # cut off mid-write
    assert daily_file.read_bars(f) == {"SPY": {"s": "SPY", "t": ["2026-12-15T14:30:00Z", "2026-12-16T14:30:00Z"], "c": [688.57, 696.15]}}
    assert daily_file.read_bars(tmp_path / "none.jsonl") == {}


def test_cli_lists_what_is_left_refuses_a_thin_file_and_carries_verified_moves_to_the_desk(tmp_path, capsys):
    everything = daily_file.instruments(SNAP)
    asia = daily_file.instruments(SNAP, ["hk_cn", "sg"])
    assert len(everything) == 98 and len(asia) == 33 and {i["group"] for i in asia} == {"hk_cn", "sg"}
    dec = json.loads((REP / "decisions.json").read_text())
    c = next(x for x in dec["calls"] if x["symbol"] == "NVDA")
    close = round(c["stop"] * 0.6, 2)                                 # far below the exit: held back unless verified
    bars = tmp_path / "bars.jsonl"
    bars.write_text(json.dumps({"s": "NVDA", "t": ["2026-12-15T14:30:00Z", "2026-12-16T14:30:00Z"], "c": [close + 1, close]}) + "\n")
    base = ["daily-file", "--snapshot", str(SNAP), "--bars", str(bars)]
    assert main(base + ["--list"]) == 0
    left = json.loads(capsys.readouterr().out)
    assert len(left) == 97 and "NVDA" not in {i["symbol"] for i in left} and left[0]["contract_id"]
    out = tmp_path / "2026-12-16.json"
    assert main(base + ["--session-date", "2026-12-16", "--out", str(out)]) == 1      # 97 of 98 missing: do not publish
    app = tmp_path / "data.json"
    build = ["app-data", "--reports", str(REP), "--snapshot", str(SNAP), "--daily", str(out), "--out", str(app)]
    assert main(build) == 0 and json.loads(app.read_text())["daily"]["check"] == ["NVDA"]
    main(base + ["--session-date", "2026-12-16", "--out", str(out), "--verified", "NVDA=no split in IBKR history; real move"])
    assert main(build) == 0
    d = json.loads(app.read_text())["daily"]
    assert d["check"] == [] and d["rows"]["NVDA"]["verified"] == "no split in IBKR history; real move"
    assert {"symbol": "NVDA", "rule": "exit"}.items() <= d["exceptions"][0].items()
