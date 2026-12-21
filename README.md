<a href="#install"><img src="assets/banner.svg" width="100%" alt="prosperity-fidelity: why didn't my trading results match the official ones?"></a>

<p align="center">
  <a href="#install"><img src="assets/btn-install.svg" height="36" alt="Install"></a>
  <a href="#what-i-found-replaying-my-own-submissions"><img src="assets/btn-findings.svg" height="36" alt="What I found"></a>
  <a href="https://daniph04.github.io"><img src="assets/btn-dani.svg" height="36" alt="Ask DANI about it"></a>
</p>

**My trading results on my computer didn't always match the official ones. I made this small tool to find out why.**

**The problem.** In IMC Prosperity, a trading competition, you test your program at home before you send it. Sometimes the home test says one thing and the official result says another.

**What I did.** I built a tool with AI coding tools that puts both results side by side and shows the first moment where they stop matching.

**What came out.** I tried it on my four official results. In three of them, the home test was within half a percent of the official profit. In the other one it was 2.1% off. I also sent three fixes to the home tester, which is someone else's project.

**What I learned.** A small mistake in how you load the data can change everything. If you count your own trades twice, the profit looks up to 3.8 times bigger than it really was.

*The rest of this page is for people who want to use it.*

## What it does

`prosperity-fidelity` takes an official result from the Prosperity platform, replays the same
algorithm on exactly the same market data with the community backtester
([prosperity4btest](https://github.com/nabayansaha/imc-prosperity-4-backtester)), and tells you where
the two disagree: PnL, every fill, and the first timestamp where your position differs.

```text
$ prosperity-fidelity "Official Result 270996.zip"

| | Official | Backtester | Gap |
| --- | ---: | ---: | ---: |
| PnL (fills marked at final mid) | 101,956 | 101,878 | -78 |
| Fill volume | 5,253 | 5,303 | 50 |
| Taker volume (crossed the book) | 2,210 | 2,209 | -1 |

- Fill recall 99.7%: share of the official fill volume the backtester reproduced at the same timestamp, side and price.
- Fill precision 98.8%: share of the backtester's fill volume that also happened officially.
- Valuation gap -508: the platform reported 101,449; the same official fills marked at the final mid give 101,956.
- First divergence at timestamp 65,700 on ASH_COATED_OSMIUM: official position -40, backtester -36.
```

I built this after [my solo IMC Prosperity 4 entry](https://github.com/daniph04/imc-prosperity-4-case-study). The case study explains the competition; this repository contains the reusable comparison tool. The upstream backtester remains a separate community project.

## Install

```bash
pip install git+https://github.com/daniph04/prosperity-fidelity
```

Python 3.10+. It installs `prosperity4btest` as the backtesting engine.

## Use

Download a result from the platform (the zip with `<id>.log`, `<id>.json` and `<id>.py`) and run:

```bash
prosperity-fidelity path/to/result.zip            # replays the .py inside the zip
prosperity-fidelity path/to/result.log my_algo.py  # or any algorithm file against that run
prosperity-fidelity result.zip --json report.json  # also save the numbers
```

Options:

| Option | Meaning |
| --- | --- |
| `--match-trades all\|worse\|none` | how prosperity4btest fills resting orders against market trades (default `all`) |
| `--own-fills maker\|drop\|keep` | how your official fills enter the replay's market data (default `maker`, see below) |
| `--limit PRODUCT:LIMIT` | override a position limit (repeatable) |

## How it works

1. **Read the official log.** `activitiesLog` is the order book your algorithm saw at every timestamp
   plus the platform's PnL. `tradeHistory` mixes your fills (buyer or seller is `SUBMISSION`) with trades
   between other participants.
2. **Rebuild the market for the replay.** The book goes in as-is. For the trades, your own fills need care:
   - fills where you **crossed the book** (taker) are dropped, because the book already has that liquidity
     and the backtester will fill you from it again;
   - fills where **someone traded against your resting order** (maker) are kept as anonymous market trades,
     because they are the only record of that order flow.
3. **Replay and compare.** The algorithm runs through `prosperity4btest` with the official position limits.
   Both sides are valued the same way (fills marked at the final mid price), so the PnL gap measures
   execution, and the platform's own valuation is shown separately.

## What I found replaying my own submissions

I replayed my four official submissions from IMC Prosperity 4 rounds 1-4 (entered solo as Tomato Cartel).
PnL is fills marked at the final mid; prosperity4btest 5.0.0.

**Default settings reproduce the official runs closely**

| Round | Official | Backtester | Gap | Fill recall | Fill precision |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 101,956 | 101,878 | -0.1% | 99.7% | 98.8% |
| 2 | 9,707 | 9,742 | +0.4% | 100.0% | 95.3% |
| 3 | 67,186 | 65,798 | -2.1% | 83.1% | 81.5% |
| 4 | 8,822 | 8,822 | 0.0% | 100.0% | 100.0% |

**How your own fills are imported changes everything**

| Round | Official | `keep` all own fills | `drop` all own fills | `maker` (default) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 101,956 | 389,294 | 83,333 | 101,878 |
| 2 | 9,707 | 17,944 | 8,028 | 9,742 |
| 3 | 67,186 | 132,984 | 65,798 | 65,798 |
| 4 | 8,822 | 14,589 | 6,694 | 8,822 |

Keeping them double-counts your taker fills (1.6x to 3.8x the real PnL). Dropping them loses every fill
where a bot traded against your quotes (up to -24%).

**Position limits in prosperity4btest 5.0.0**

The 5.0.0 release only knows the round 5 limits; every round 0-4 product falls back to 50. Without the
official limits (80 / 200 / 300), the same four replays give 5,180, 0, 17,068 and 1,792: between -75% and
-100% of the official PnL. This tool always passes the official limits.

**The official engine repeats old market trades**

The Prosperity wiki describes `state.market_trades` as the trades since the last `TradingState`, but my
round 4 algorithm (which scores counterparties from `market_trades`) only reproduces the official run if
each product keeps showing its last market trades until it trades again, which is what prosperity4btest
does. Clearing them every timestamp makes the replay diverge from timestamp 31,800 and overstate PnL by
14.8%. If your strategy reads `market_trades`, expect the same old trades to come back.

**Round 3** diverges from timestamp 20,000. That algorithm keeps state in instance attributes instead of
`traderData`, which the platform does not promise to keep between calls; I have not confirmed that this
is the cause.

## Limits

- Valuation: the platform's reported PnL is not exactly fills marked at mid (-508 on 101,449 in round 1).
  The report shows that gap separately instead of mixing it with execution.
- Only what the log records can be replayed. Orders that rested without being filled leave no trace, so a
  different algorithm on the same log is only as good as the backtester's fill model.
- Conversions and manual challenges are not covered.

## Contributing

Issues and pull requests are welcome, especially official logs from other strategies (only the numbers in
the report are needed, not your code). See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
