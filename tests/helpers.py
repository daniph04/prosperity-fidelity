from __future__ import annotations

import json
import zipfile
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
HEADER = (
    "day;timestamp;product;bid_price_1;bid_volume_1;bid_price_2;bid_volume_2;bid_price_3;bid_volume_3;"
    "ask_price_1;ask_volume_1;ask_price_2;ask_volume_2;ask_price_3;ask_volume_3;mid_price;profit_and_loss"
)


def trade(timestamp: int, price: float, quantity: int, buyer: str = "", seller: str = "") -> dict:
    return {
        "timestamp": timestamp,
        "buyer": buyer,
        "seller": seller,
        "symbol": "EMERALDS",
        "currency": "XIRECS",
        "price": price,
        "quantity": quantity,
    }


def official_log() -> dict:
    """A five-step official run of tests/fixtures/taker_then_maker.py.

    t=0: the algorithm takes the 2 visible units at 10002 (taker fill); the other 2 rest unfilled.
    t=200: another participant sells 3 into its 9999 bid (maker fill).
    t=300: two other participants trade 1 at 10000.
    """
    rows = [HEADER]
    for ts in range(0, 500, 100):
        pnl = -1.0 if ts == 400 else 0.0
        rows.append(f"1;{ts};EMERALDS;9998;5;;;;;10002;2;;;;;10000.0;{pnl}")

    return {
        "submissionId": "test",
        "activitiesLog": "\n".join(rows),
        "logs": [],
        "tradeHistory": [
            trade(0, 10002.0, 2, buyer="SUBMISSION"),
            trade(200, 9999.0, 3, buyer="SUBMISSION", seller="Mark 01"),
            trade(300, 10000.0, 1, buyer="Mark 02", seller="Mark 03"),
        ],
    }


def write_result_zip(folder: Path) -> Path:
    path = folder / "123456.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("123456.log", json.dumps(official_log()))
        archive.writestr("123456.json", "{}")
        archive.writestr("123456.py", (FIXTURES / "taker_then_maker.py").read_text())
    return path
