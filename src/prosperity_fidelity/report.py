"""Human-readable and JSON reports."""

from __future__ import annotations

import json
from dataclasses import asdict

from prosperity_fidelity.compare import Comparison


def _money(x: float) -> str:
    return f"{x:,.0f}"


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def to_markdown(c: Comparison, title: str = "Fidelity report") -> str:
    lines = [
        f"# {title}",
        "",
        (
            f"Backtester: prosperity4btest {c.backtester_version}, `--match-trades {c.match_trades}`, "
            f"`--own-fills {c.own_fills}`, "
            f"{c.timestamps:,} timestamps."
        ),
        "",
        "## Summary",
        "",
        "| | Official | Backtester | Gap |",
        "| --- | ---: | ---: | ---: |",
        (
            f"| PnL (fills marked at final mid) | {_money(c.total('official_pnl'))} | {_money(c.total('local_pnl'))} "
            f"| {_money(c.pnl_gap)} |"
        ),
        (
            f"| Fill volume | {int(c.total('official_volume')):,} | {int(c.total('local_volume')):,} "
            f"| {int(c.total('local_volume') - c.total('official_volume')):,} |"
        ),
        (
            f"| Taker volume (crossed the book) | {int(c.total('official_taker_volume')):,} "
            f"| {int(c.total('local_taker_volume')):,} "
            f"| {int(c.total('local_taker_volume') - c.total('official_taker_volume')):,} |"
        ),
        "",
        (
            f"- **Fill recall {_pct(c.fill_recall)}**: share of the official fill volume the backtester reproduced "
            "at the same timestamp, side and price."
        ),
        (
            f"- **Fill precision {_pct(c.fill_precision)}**: share of the backtester's fill volume that also "
            "happened officially."
        ),
        (
            f"- **Valuation gap {_money(c.valuation_gap)}**: the platform reported "
            f"{_money(c.total('official_reported_pnl'))}; the same official fills marked at the final mid give "
            f"{_money(c.total('official_pnl'))}. This part of the gap is valuation, not execution."
        ),
    ]

    if c.first_divergence is None:
        lines.append("- **Positions match at every timestamp.**")
    else:
        d = c.first_divergence
        lines.append(
            f"- **First divergence at timestamp {d.timestamp:,}** on {d.product}: official position "
            f"{d.official_position}, backtester {d.local_position}."
        )

    lines += [
        "",
        "## By product",
        "",
        (
            "| Product | Official PnL | Backtester PnL | Official volume | Backtester volume | Matched | "
            "Position agreement | Final position (official / backtester) |"
        ),
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for p in c.products:
        lines.append(
            f"| {p.product} | {_money(p.official_pnl)} | {_money(p.local_pnl)} | {p.official_volume:,} "
            f"| {p.local_volume:,} | {p.matched_volume:,} | {_pct(p.position_agreement)} "
            f"| {p.official_final_position} / {p.local_final_position} |"
        )

    if c.limits:
        limits = ", ".join(f"{k} {v}" for k, v in sorted(c.limits.items()))
        lines += ["", f"Position limits passed to the backtester: {limits}."]

    return "\n".join(lines) + "\n"


def to_json(c: Comparison) -> str:
    data = asdict(c)
    data["summary"] = {
        "official_pnl": c.total("official_pnl"),
        "local_pnl": c.total("local_pnl"),
        "pnl_gap": c.pnl_gap,
        "official_reported_pnl": c.total("official_reported_pnl"),
        "valuation_gap": c.valuation_gap,
        "fill_recall": c.fill_recall,
        "fill_precision": c.fill_precision,
    }
    return json.dumps(data, indent=2)
