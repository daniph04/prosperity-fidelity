"""Read an official IMC Prosperity 4 submission result.

The platform gives you a zip with three files: ``<id>.log`` (the full run), ``<id>.json``
(summary for the dashboard) and ``<id>.py`` (the algorithm you uploaded). This module only
needs the ``.log``, which is a single JSON object::

    {"submissionId": ..., "activitiesLog": "<csv>", "logs": [...], "tradeHistory": [...]}

``activitiesLog`` is the order book the algorithm saw at every timestamp plus the platform's
profit and loss per product. ``tradeHistory`` mixes the algorithm's own fills (buyer or seller
is ``SUBMISSION``) with trades between other participants.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

SUBMISSION = "SUBMISSION"


@dataclass(frozen=True)
class Fill:
    timestamp: int
    symbol: str
    side: str  # "buy" or "sell"
    price: float
    quantity: int

    @property
    def signed_quantity(self) -> int:
        return self.quantity if self.side == "buy" else -self.quantity


@dataclass(frozen=True)
class BookTop:
    best_bid: int | None
    best_ask: int | None
    mid: float


@dataclass
class OfficialRun:
    day: int
    products: list[str]
    timestamps: list[int]
    activities_csv: str
    tops: dict[tuple[int, str], BookTop]
    reported_pnl: dict[str, float]
    fills: list[Fill]
    market_trades: list[dict]  # trades between other participants
    fill_trades: list[dict] = field(default_factory=list)  # raw trade-history entry of each fill
    algorithm_source: str | None = None

    @property
    def last_timestamp(self) -> int:
        return self.timestamps[-1]

    def final_mid(self, product: str) -> float:
        return self.tops[(self.last_timestamp, product)].mid


def is_taker(fill: Fill, top: BookTop | None) -> bool:
    """A fill is a taker fill if it crossed the order book visible at its timestamp."""
    if top is None:
        return False
    if fill.side == "buy":
        return top.best_ask is not None and fill.price >= top.best_ask
    return top.best_bid is not None and fill.price <= top.best_bid


def _int_or_none(raw: str) -> int | None:
    return int(float(raw)) if raw not in ("", None) else None


def fill_from_trade(trade: dict) -> Fill | None:
    if trade["buyer"] == SUBMISSION:
        side = "buy"
    elif trade["seller"] == SUBMISSION:
        side = "sell"
    else:
        return None

    return Fill(int(trade["timestamp"]), trade["symbol"], side, float(trade["price"]), int(trade["quantity"]))


def parse_official_log(raw: str, algorithm_source: str | None = None) -> OfficialRun:
    data = json.loads(raw)
    if not isinstance(data, dict) or "activitiesLog" not in data or "tradeHistory" not in data:
        raise ValueError(
            "not a Prosperity 4 submission log: expected a JSON object with activitiesLog and tradeHistory"
        )

    activities_csv = data["activitiesLog"].rstrip("\n") + "\n"
    rows = list(csv.DictReader(io.StringIO(activities_csv), delimiter=";"))
    if not rows:
        raise ValueError("the activities log is empty")

    tops: dict[tuple[int, str], BookTop] = {}
    reported_pnl: dict[str, float] = {}
    last_seen: dict[str, int] = {}
    days = set()
    for row in rows:
        timestamp = int(row["timestamp"])
        product = row["product"]
        days.add(int(row["day"]))
        tops[(timestamp, product)] = BookTop(
            best_bid=_int_or_none(row["bid_price_1"]),
            best_ask=_int_or_none(row["ask_price_1"]),
            mid=float(row["mid_price"]),
        )
        if timestamp >= last_seen.get(product, -1):
            last_seen[product] = timestamp
            reported_pnl[product] = float(row["profit_and_loss"])

    if len(days) != 1:
        raise ValueError(f"expected one day in the activities log, found {sorted(days)}")

    own: list[tuple[Fill, dict]] = []
    market_trades = []
    for trade in data["tradeHistory"]:
        fill = fill_from_trade(trade)
        if fill is None:
            market_trades.append(trade)
        else:
            own.append((fill, trade))

    own.sort(key=lambda pair: pair[0].timestamp)

    return OfficialRun(
        day=days.pop(),
        products=sorted(last_seen),
        timestamps=sorted({ts for ts, _ in tops}),
        activities_csv=activities_csv,
        tops=tops,
        reported_pnl=reported_pnl,
        fills=[fill for fill, _ in own],
        market_trades=market_trades,
        fill_trades=[trade for _, trade in own],
        algorithm_source=algorithm_source,
    )


def load_official_run(path: Path) -> OfficialRun:
    """Load a result from the ``.log`` file or straight from the zip the platform gives you."""
    path = Path(path)
    if path.suffix.lower() != ".zip":
        return parse_official_log(path.read_text(encoding="utf-8"))

    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        logs = [n for n in names if n.endswith(".log")]
        if len(logs) != 1:
            raise ValueError(f"expected exactly one .log file in {path.name}, found {logs}")
        sources = [n for n in names if n.endswith(".py")]
        source = archive.read(sources[0]).decode("utf-8") if len(sources) == 1 else None
        return parse_official_log(archive.read(logs[0]).decode("utf-8"), algorithm_source=source)
