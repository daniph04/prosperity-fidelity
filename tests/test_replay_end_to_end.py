from __future__ import annotations

import json

import pytest

from prosperity_fidelity.cli import main
from prosperity_fidelity.compare import compare
from prosperity_fidelity.limits import limits_for
from prosperity_fidelity.official_log import parse_official_log
from prosperity_fidelity.replay import replay_market_trades, run_local
from tests.helpers import FIXTURES, official_log, write_result_zip

ALGORITHM = FIXTURES / "taker_then_maker.py"


def run(own_fills: str):
    official = parse_official_log(json.dumps(official_log()))
    local = run_local(official, ALGORITHM, limits_for(official.products), "all", own_fills)
    return compare(official, local)


def test_maker_policy_drops_taker_fills_and_anonymises_maker_fills():
    official = parse_official_log(json.dumps(official_log()))
    trades = replay_market_trades(official, "maker")

    assert [(t["timestamp"], t["price"], t["buyer"], t["seller"]) for t in trades] == [
        (200, 9999.0, "", "Mark 01"),
        (300, 10000.0, "Mark 02", "Mark 03"),
    ]


def test_default_policy_reproduces_the_official_run():
    c = run("maker")

    assert c.fill_recall == 1.0
    assert c.fill_precision == 1.0
    assert c.first_divergence is None
    assert c.pnl_gap == 0.0


def test_keeping_own_fills_double_counts_the_taker_fill():
    c = run("keep")

    # the 2 units that rested at t=0 now also fill against the official taker fill
    assert c.total("local_volume") == 7
    assert c.fill_recall == 1.0
    assert c.fill_precision == pytest.approx(5 / 7)


def test_dropping_own_fills_loses_the_maker_fill():
    c = run("drop")

    assert c.total("local_volume") == 2
    assert c.fill_recall == pytest.approx(2 / 5)
    assert c.first_divergence is not None and c.first_divergence.timestamp == 300


def test_cli_uses_the_algorithm_inside_the_zip(tmp_path, capsys):
    out = tmp_path / "report.json"
    assert main([str(write_result_zip(tmp_path)), "--json", str(out)]) == 0

    assert "Fill recall 100.0%" in capsys.readouterr().out
    assert json.loads(out.read_text())["summary"]["fill_precision"] == 1.0
