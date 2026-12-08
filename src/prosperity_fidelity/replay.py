"""Replay an algorithm on the exact data of an official run with prosperity4btest."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from prosperity_fidelity.official_log import SUBMISSION, Fill, OfficialRun, is_taker

TRADES_HEADER = "timestamp;buyer;seller;symbol;currency;price;quantity\n"
ROUND_FOR_REPLAY = 0
OWN_FILL_POLICIES = ("maker", "drop", "keep")


@dataclass
class LocalRun:
    fills: list[Fill]
    reported_pnl: dict[str, float]
    backtester_version: str
    match_trades: str
    limits: dict[str, int]
    own_fills: str = "maker"


def replay_market_trades(run: OfficialRun, own_fills: str = "maker") -> list[dict]:
    """Market trades for the replay, rebuilt from the official trade history.

    Your own official fills need care, or the replay counts them twice:

    - ``maker`` (default): drop your taker fills, because the order book in the prices file already
      holds that liquidity and the backtester fills you from it again; keep your maker fills as
      anonymous market trades, because they are the only record of participants who traded
      against your resting quotes.
    - ``drop``: drop all of your fills (what you get if you only keep trades between others).
    - ``keep``: keep all of them as market trades (what importing the log naively does).
    """
    if own_fills not in OWN_FILL_POLICIES:
        raise ValueError(f"own_fills must be one of {OWN_FILL_POLICIES}, got {own_fills!r}")

    trades = list(run.market_trades)
    for fill, raw in zip(run.fills, run.fill_trades):
        if own_fills == "drop":
            continue
        if own_fills == "maker":
            if is_taker(fill, run.tops.get((fill.timestamp, fill.symbol))):
                continue
            raw = {
                **raw,
                "buyer": "" if raw["buyer"] == SUBMISSION else raw["buyer"],
                "seller": "" if raw["seller"] == SUBMISSION else raw["seller"],
            }
        trades.append(raw)

    trades.sort(key=lambda t: int(t["timestamp"]))
    return trades


def write_dataset(run: OfficialRun, root: Path, own_fills: str = "maker") -> None:
    """Write the official order book and market trades in the data layout prosperity4btest reads."""
    folder = root / f"round{ROUND_FOR_REPLAY}"
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"round_{ROUND_FOR_REPLAY}_day_{run.day}"

    (folder / f"prices_{stem}.csv").write_text(run.activities_csv, encoding="utf-8")

    lines = [TRADES_HEADER]
    for t in replay_market_trades(run, own_fills):
        lines.append(
            ";".join(
                [
                    str(t["timestamp"]),
                    t.get("buyer") or "",
                    t.get("seller") or "",
                    t["symbol"],
                    t.get("currency") or "XIRECS",
                    str(t["price"]),
                    str(t["quantity"]),
                ]
            )
            + "\n"
        )
    (folder / f"trades_{stem}.csv").write_text("".join(lines), encoding="utf-8")


def load_trader_module(algorithm: Path) -> ModuleType:
    """Import an algorithm file the way the platform and prosperity4btest do (``from datamodel import ...``)."""
    from prosperity4bt import datamodel

    sys.modules["datamodel"] = datamodel
    folder = str(algorithm.parent.resolve())
    if folder not in sys.path:
        sys.path.append(folder)

    module_name = f"_fidelity_algorithm_{abs(hash(str(algorithm.resolve())))}"
    spec = importlib.util.spec_from_file_location(module_name, algorithm)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot import {algorithm}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    if not hasattr(module, "Trader"):
        raise ImportError(f"{algorithm} does not define a Trader class")
    return module


def backtester_version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("prosperity4btest")
    except PackageNotFoundError:
        return "unknown"


def run_local(
    run: OfficialRun,
    algorithm: Path,
    limits: dict[str, int],
    match_trades: str = "all",
    own_fills: str = "maker",
) -> LocalRun:
    from prosperity4bt.file_reader import FileSystemReader
    from prosperity4bt.models import TradeMatchingMode
    from prosperity4bt.runner import run_backtest

    module = load_trader_module(algorithm)

    with tempfile.TemporaryDirectory(prefix="prosperity-fidelity-") as tmp:
        root = Path(tmp)
        write_dataset(run, root, own_fills)
        # The algorithm's prints are captured per timestamp by the backtester; keep the console clean.
        with contextlib.redirect_stdout(io.StringIO()):
            result = run_backtest(
                module.Trader(),
                FileSystemReader(root),
                ROUND_FOR_REPLAY,
                run.day,
                False,
                TradeMatchingMode(match_trades),
                False,
                False,
                limits,
            )

    fills = []
    for row in result.trades:
        trade = row.trade
        if trade.buyer == SUBMISSION:
            fills.append(Fill(trade.timestamp, trade.symbol, "buy", float(trade.price), int(trade.quantity)))
        elif trade.seller == SUBMISSION:
            fills.append(Fill(trade.timestamp, trade.symbol, "sell", float(trade.price), int(trade.quantity)))
    fills.sort(key=lambda f: f.timestamp)

    reported_pnl: dict[str, float] = {}
    for activity in result.activity_logs:
        reported_pnl[activity.columns[2]] = float(activity.columns[-1])

    return LocalRun(fills, reported_pnl, backtester_version(), match_trades, limits, own_fills)
