from __future__ import annotations

import json

import pytest

from prosperity_fidelity.official_log import BookTop, Fill, is_taker, load_official_run, parse_official_log
from tests.helpers import official_log, write_result_zip


def test_parses_book_fills_and_market_trades():
    run = parse_official_log(json.dumps(official_log()))

    assert run.day == 1
    assert run.products == ["EMERALDS"]
    assert run.timestamps == [0, 100, 200, 300, 400]
    assert run.tops[(0, "EMERALDS")] == BookTop(best_bid=9998, best_ask=10002, mid=10000.0)
    assert run.reported_pnl == {"EMERALDS": -1.0}
    assert run.fills == [Fill(0, "EMERALDS", "buy", 10002.0, 2), Fill(200, "EMERALDS", "buy", 9999.0, 3)]
    assert len(run.fill_trades) == 2
    assert [t["buyer"] for t in run.market_trades] == ["Mark 02"]


def test_loads_log_and_algorithm_from_result_zip(tmp_path):
    run = load_official_run(write_result_zip(tmp_path))

    assert len(run.fills) == 2
    assert run.algorithm_source is not None and "class Trader" in run.algorithm_source


def test_rejects_other_json():
    with pytest.raises(ValueError, match="not a Prosperity 4 submission log"):
        parse_official_log(json.dumps({"hello": "world"}))


@pytest.mark.parametrize(
    ("fill", "expected"),
    [
        (Fill(0, "X", "buy", 10002, 1), True),
        (Fill(0, "X", "buy", 9999, 1), False),
        (Fill(0, "X", "sell", 9998, 1), True),
        (Fill(0, "X", "sell", 10001, 1), False),
    ],
)
def test_taker_means_crossing_the_visible_book(fill, expected):
    assert is_taker(fill, BookTop(best_bid=9998, best_ask=10002, mid=10000.0)) is expected


def test_fill_without_book_is_not_taker():
    assert is_taker(Fill(0, "X", "buy", 10002, 1), None) is False
