"""Command line entry point: ``prosperity-fidelity <result.zip | result.log> [algorithm.py]``."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from prosperity_fidelity.compare import compare
from prosperity_fidelity.limits import limits_for
from prosperity_fidelity.official_log import load_official_run
from prosperity_fidelity.replay import run_local
from prosperity_fidelity.report import to_json, to_markdown


def parse_limit(raw: str) -> tuple[str, int]:
    product, sep, number = raw.partition(":")
    if not sep or not product or not number.strip().lstrip("-").isdigit():
        raise argparse.ArgumentTypeError(f"expected PRODUCT:LIMIT, got {raw!r}")
    return product.strip(), int(number)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prosperity-fidelity",
        description=(
            "Replay your IMC Prosperity 4 algorithm on the exact data of an official run and measure "
            "how closely the local backtester (prosperity4btest) reproduces the official result."
        ),
    )
    parser.add_argument("result", type=Path, help="the result zip from the platform, or the .log inside it")
    parser.add_argument(
        "algorithm",
        type=Path,
        nargs="?",
        help="algorithm file to replay (defaults to the .py inside the result zip)",
    )
    parser.add_argument(
        "--match-trades",
        choices=["all", "worse", "none"],
        default="all",
        help="how prosperity4btest matches your orders against market trades (default: all)",
    )
    parser.add_argument(
        "--own-fills",
        choices=["maker", "drop", "keep"],
        default="maker",
        help=(
            "how your official fills enter the replay's market trades: 'maker' (default) keeps only the ones "
            "where someone traded against your resting order, 'drop' removes all, 'keep' keeps all"
        ),
    )
    parser.add_argument(
        "--limit",
        type=parse_limit,
        action="append",
        default=[],
        metavar="PRODUCT:LIMIT",
        help="override a position limit; repeat for several products",
    )
    parser.add_argument("--json", type=Path, help="also write the comparison as JSON to this file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    official = load_official_run(args.result)
    limits = limits_for(official.products, dict(args.limit))

    with tempfile.TemporaryDirectory(prefix="prosperity-fidelity-algo-") as tmp:
        algorithm = args.algorithm
        if algorithm is None:
            if official.algorithm_source is None:
                print("error: pass the algorithm file; the result has no .py inside", file=sys.stderr)
                return 2
            algorithm = Path(tmp) / "submitted_algorithm.py"
            algorithm.write_text(official.algorithm_source, encoding="utf-8")

        local = run_local(official, algorithm, limits, args.match_trades, args.own_fills)

    comparison = compare(official, local)
    print(to_markdown(comparison, title=f"Fidelity report: {args.result.name}"))

    if args.json is not None:
        args.json.write_text(to_json(comparison), encoding="utf-8")
        print(f"Wrote {args.json}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
