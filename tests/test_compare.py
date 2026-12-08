from __future__ import annotations

from prosperity_fidelity.compare import mark_to_mid, matched_volume, position_paths
from prosperity_fidelity.official_log import Fill


def test_mark_to_mid():
    fills = [Fill(0, "X", "buy", 10002, 2), Fill(200, "X", "buy", 9999, 3)]
    assert mark_to_mid(fills, 10000.0) == -1.0


def test_position_path_is_the_position_seen_when_called():
    fills = [Fill(0, "X", "buy", 1, 2), Fill(200, "X", "sell", 1, 5)]
    assert position_paths(fills, [0, 100, 200, 300]) == [0, 2, 2, -3]


def test_matched_volume_needs_same_timestamp_side_and_price():
    official = [Fill(0, "X", "buy", 10, 5), Fill(100, "X", "sell", 11, 2)]
    local = [Fill(0, "X", "buy", 10, 3), Fill(100, "X", "sell", 12, 2), Fill(200, "X", "buy", 10, 1)]
    assert matched_volume(official, local) == 3


def test_limits_cover_round_1_to_4_products_and_accept_overrides():
    from prosperity_fidelity.limits import limits_for

    limits = limits_for(["ASH_COATED_OSMIUM", "HYDROGEL_PACK", "VEV_5000", "UNKNOWN"], {"VEV_5000": 1})
    assert limits == {"ASH_COATED_OSMIUM": 80, "HYDROGEL_PACK": 200, "VEV_5000": 1}
