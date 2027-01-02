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


def test_the_prior_close_comes_from_the_record_when_the_feed_rewrites_yesterdays_bar(tmp_path, capsys):
    # 24 December 2026: IBKR's daily bar for 23 December carried the 24 December close for seven Hong Kong names
    # (700: 359 for both days). The close on record for 23 December, 360.6, matched the hourly bars and the
    # exchange's own prior close. Measured from the rewritten bar the day's move would read 0.00%, not -0.44%.
    t = ["2026-12-22T01:30:00Z", "2026-12-23T01:30:00Z", "2026-12-24T01:30:00Z"]
    previous = {"session_date": "2026-12-23", "closes": {
        "700": {"close": 360.6, "prior_close": 344.6, "bar_time": t[1]},
        "823": {"close": 39.38, "prior_close": 39.08, "bar_time": t[1]},
        "5": {"close": 123, "prior_close": 120.9, "bar_time": t[1]},
        "941": {"close": 78.1, "prior_close": 77.9, "bar_time": t[0]}}}          # a record of an older session
    bars = {"700": {"s": "700", "t": t, "c": [344.6, 359, 359]},
            "823": {"s": "823", "t": t, "c": [39.08, 39.28, 39.28]},
            "5": {"s": "5", "t": t, "c": [120.9, 123, 123.4]},
            "941": {"s": "941", "t": t, "c": [78.1, 79.3, 79.2]},
            "NEW": {"s": "NEW", "t": t, "c": [1.0, 1.1, 1.2]},
            "GAP": {"s": "GAP", "t": t, "c": [5.0, None, 5.2]}}
    previous["closes"]["GAP"] = {"close": 5.1, "prior_close": 5.0, "bar_time": t[1]}
    doc = daily_file.build(bars, list(bars), "2026-12-24", retrieved_at_utc=NOW, previous=previous)
    assert doc["closes"]["700"] == {"close": 359, "prior_close": 360.6, "bar_time": t[2]}
    assert doc["closes"]["823"]["prior_close"] == 39.38 and doc["closes"]["GAP"]["prior_close"] == 5.1
    # the reply's own prior bar stands where the record agrees, is for another session, or has no such name
    assert [doc["closes"][s]["prior_close"] for s in ("5", "941", "NEW")] == [123, 79.3, 1.1]
    assert doc["prior_restated"] == {"700": {"bar_time": t[1], "reply": 359, "record": 360.6},
                                     "823": {"bar_time": t[1], "reply": 39.28, "record": 39.38},
                                     "GAP": {"bar_time": t[1], "reply": None, "record": 5.1}}
    plain = daily_file.build(bars, ["700"], "2026-12-24", retrieved_at_utc=NOW)
    assert plain["closes"]["700"]["prior_close"] == 359 and "prior_restated" not in plain
    assert "prior_restated" not in daily_file.build(bars, ["5", "941"], "2026-12-24", retrieved_at_utc=NOW, previous=previous)
    # the command takes the record as a file and says which prior closes it replaced
    (tmp_path / "bars.jsonl").write_text("\n".join(json.dumps(b) for b in bars.values()) + "\n")
    (tmp_path / "2026-12-23.json").write_text(json.dumps(previous))
    out = tmp_path / "2026-12-24-asia.json"
    main(["daily-file", "--snapshot", str(SNAP), "--bars", str(tmp_path / "bars.jsonl"), "--groups", "hk_cn",
          "--session-date", "2026-12-24", "--previous", str(tmp_path / "2026-12-23.json"), "--out", str(out)])
    said = capsys.readouterr().out
    assert "700 360.6 on record, 359 in this reply (-0.44%)" in said and "823 39.38 on record" in said
    assert json.loads(out.read_text())["prior_restated"]["700"]["record"] == 360.6


def test_newest_session_looks_at_every_fetched_branch(tmp_path):
    import subprocess

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    d = tmp_path / "data/daily"
    d.mkdir(parents=True)
    (d / "2026-12-22.json").write_text("{}")
    (d / "2026-12-23-asia.json").write_text("{}")
    git("add", ".")
    git("commit", "-qm", "main")
    assert daily_file.newest_session(tmp_path) == "2026-12-22"           # a pre-market Asia file is not a session
    # the daily update is pushed to its own branch; main gets the file only when the pull request is merged
    git("checkout", "-qb", "work")
    (d / "2026-12-24.json").write_text("{}")
    git("add", ".")
    git("commit", "-qm", "work")
    git("update-ref", "refs/remotes/origin/work", "HEAD")
    git("checkout", "-q", "-")
    assert not (d / "2026-12-24.json").exists() and daily_file.newest_session(tmp_path) == "2026-12-24"
    assert daily_file.newest_session(tmp_path / "nowhere") is None


def test_a_reply_that_is_right_can_be_accepted_over_the_record_with_evidence(tmp_path, capsys):
    # Monday 28 December 2026: Stock Connect was shut on Friday 25 December while Shanghai traded, and IBKR puts
    # Friday's close on Thursday's bar. The record holds Thursday's close (1526.75); the quote snapshot's prior close
    # (1531.49) says the reply is right, so the day's move is measured from the reply, and the file says why.
    t = ["2026-12-23T01:30:00Z", "2026-12-24T01:30:00Z", "2026-12-28T01:30:00Z"]
    previous = {"session_date": "2026-12-24", "closes": {
        "600519": {"close": 1526.75, "prior_close": 1535.84, "bar_time": t[1]},
        "700": {"close": 359, "prior_close": 360.6, "bar_time": t[1]}}}
    bars = {"600519": {"s": "600519", "t": t, "c": [1535.84, 1531.49, 1528]},
            "700": {"s": "700", "t": t, "c": [359, 355, 361.2]}}
    why = "quote snapshot 28 Dec: prior close 1531.49"
    doc = daily_file.build(bars, ["600519", "700"], "2026-12-28", retrieved_at_utc=NOW, previous=previous,
                           accept_prior={"600519": why})
    assert doc["closes"]["600519"]["prior_close"] == 1531.49 and doc["closes"]["700"]["prior_close"] == 359
    assert doc["prior_accepted"] == {"600519": {"bar_time": t[1], "reply": 1531.49, "record": 1526.75, "evidence": why}}
    assert doc["prior_restated"] == {"700": {"bar_time": t[1], "reply": 355, "record": 359}}
    # evidence for a name whose reply and record agree is a mistake, not a note to keep
    with pytest.raises(ValueError, match="700"):
        daily_file.build(bars, ["600519"], "2026-12-28", retrieved_at_utc=NOW, previous=previous,
                         accept_prior={"600519": why, "700": "no such disagreement in this file"})
    (tmp_path / "bars.jsonl").write_text("\n".join(json.dumps(b) for b in bars.values()) + "\n")
    (tmp_path / "prev.json").write_text(json.dumps(previous))
    out = tmp_path / "asia.json"
    main(["daily-file", "--snapshot", str(SNAP), "--bars", str(tmp_path / "bars.jsonl"), "--groups", "hk_cn",
          "--session-date", "2026-12-28", "--previous", str(tmp_path / "prev.json"), "--out", str(out),
          "--accept-prior", "600519=" + why])
    said = capsys.readouterr().out
    assert "600519 1531.49 in this reply is kept" in said and "700 359 on record" in said
    assert json.loads(out.read_text())["prior_accepted"]["600519"]["evidence"] == why
