"""Compare an official run with a local replay of the same algorithm on the same data."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from prosperity_fidelity.official_log import Fill, OfficialRun, is_taker
from prosperity_fidelity.replay import LocalRun


@dataclass
class ProductComparison:
    product: str
    official_pnl: float  # official fills, marked at the final mid price
    local_pnl: float  # local fills, marked the same way
    official_reported_pnl: float  # what the platform reported (its own valuation)
    official_volume: int
    local_volume: int
    matched_volume: int
    official_taker_volume: int
    local_taker_volume: int
    position_agreement: float  # share of timestamps where both positions are equal
    official_final_position: int
    local_final_position: int


@dataclass
class Divergence:
    timestamp: int
    product: str
    official_position: int
    local_position: int


@dataclass
class Comparison:
    products: list[ProductComparison]
    first_divergence: Divergence | None
    timestamps: int
    backtester_version: str
    match_trades: str
    limits: dict[str, int] = field(default_factory=dict)
    own_fills: str = "maker"

    def total(self, attribute: str) -> float:
        return sum(getattr(p, attribute) for p in self.products)

    @property
    def fill_recall(self) -> float:
        """Share of official fill volume the replay reproduced at the same timestamp, side and price."""
        official = self.total("official_volume")
        return self.total("matched_volume") / official if official else 1.0

    @property
    def fill_precision(self) -> float:
        """Share of replay fill volume that also happened officially."""
        local = self.total("local_volume")
        return self.total("matched_volume") / local if local else 1.0

    @property
    def pnl_gap(self) -> float:
        return self.total("local_pnl") - self.total("official_pnl")

    @property
    def valuation_gap(self) -> float:
        """Difference between the platform's reported PnL and the same official fills marked at mid."""
        return self.total("official_reported_pnl") - self.total("official_pnl")


def mark_to_mid(fills: list[Fill], final_mid: float) -> float:
    cash = sum(-f.signed_quantity * f.price for f in fills)
    position = sum(f.signed_quantity for f in fills)
    return cash + position * final_mid


def matched_volume(official: list[Fill], local: list[Fill]) -> int:
    def by_key(fills: list[Fill]) -> dict[tuple[int, str, float], int]:
        volume: dict[tuple[int, str, float], int] = defaultdict(int)
        for f in fills:
            volume[(f.timestamp, f.side, f.price)] += f.quantity
        return volume

    a, b = by_key(official), by_key(local)
    return sum(min(q, b.get(key, 0)) for key, q in a.items())


def position_paths(fills: list[Fill], timestamps: list[int]) -> list[int]:
    """Position the algorithm holds when it is called at each timestamp (fills of earlier timestamps)."""
    delta: dict[int, int] = defaultdict(int)
    for f in fills:
        delta[f.timestamp] += f.signed_quantity

    path = []
    position = 0
    for ts in timestamps:
        path.append(position)
        position += delta.get(ts, 0)
    return path


def compare(official: OfficialRun, local: LocalRun) -> Comparison:
    timestamps = official.timestamps
    products = []
    first_divergence: Divergence | None = None

    for product in official.products:
        off = [f for f in official.fills if f.symbol == product]
        loc = [f for f in local.fills if f.symbol == product]
        mid = official.final_mid(product)

        off_path = position_paths(off, timestamps)
        loc_path = position_paths(loc, timestamps)
        agree = sum(1 for a, b in zip(off_path, loc_path) if a == b) / len(timestamps)

        for ts, a, b in zip(timestamps, off_path, loc_path):
            if a != b:
                if first_divergence is None or ts < first_divergence.timestamp:
                    first_divergence = Divergence(ts, product, a, b)
                break

        products.append(
            ProductComparison(
                product=product,
                official_pnl=mark_to_mid(off, mid),
                local_pnl=mark_to_mid(loc, mid),
                official_reported_pnl=official.reported_pnl.get(product, 0.0),
                official_volume=sum(f.quantity for f in off),
                local_volume=sum(f.quantity for f in loc),
                matched_volume=matched_volume(off, loc),
                official_taker_volume=sum(
                    f.quantity for f in off if is_taker(f, official.tops.get((f.timestamp, product)))
                ),
                local_taker_volume=sum(
                    f.quantity for f in loc if is_taker(f, official.tops.get((f.timestamp, product)))
                ),
                position_agreement=agree,
                official_final_position=sum(f.signed_quantity for f in off),
                local_final_position=sum(f.signed_quantity for f in loc),
            )
        )

    return Comparison(
        products=products,
        first_divergence=first_divergence,
        timestamps=len(timestamps),
        backtester_version=local.backtester_version,
        match_trades=local.match_trades,
        limits=local.limits,
        own_fills=local.own_fills,
    )
