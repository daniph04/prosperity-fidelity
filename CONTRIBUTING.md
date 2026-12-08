# Contributing

Thanks for helping make Prosperity backtests more trustworthy.

## Setup

```bash
git clone https://github.com/daniph04/prosperity-fidelity
cd prosperity-fidelity
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q && ruff check .
```

## Useful contributions

- **Reports from other strategies.** Run the tool on your own official result and open an issue with the
  summary table and the `--match-trades` / `--own-fills` settings. No code or log needed. Different
  strategies (market making, options, counterparty following) stress different parts of the engine.
- **Explaining divergences.** If you find out why a replay diverges (like round 3 in the README), a test
  that reproduces it is the best way to share it.
- **Bugs and fixes.** Small pull requests with a test are easiest to review.

Please do not commit official logs or result zips: they contain your full trading history.
