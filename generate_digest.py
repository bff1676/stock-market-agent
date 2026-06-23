from __future__ import annotations

import argparse
from pathlib import Path

from stock_agent.digest import build_digest
from stock_agent.market_data import DEFAULT_MIN_MARKET_CAP, fetch_market_snapshot

ROOT = Path(__file__).parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an end-of-day market snapshot digest.")
    parser.add_argument(
        "--lookback-days",
        type=int,
        default=1,
        help="Retained for backwards compatibility with earlier cron jobs. Not used by the current market snapshot workflow.",
    )
    parser.add_argument("--movers-count", type=int, default=5, help="Number of top gainers and losers to include")
    parser.add_argument("--news-count", type=int, default=5, help="Number of notable market-news headlines to include")
    parser.add_argument(
        "--min-market-cap",
        type=float,
        default=DEFAULT_MIN_MARKET_CAP,
        help="Minimum market cap for mover lists, in dollars. Default is 100000000 (100M).",
    )
    parser.add_argument("--output", type=Path, default=None, help="Optional markdown output path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    snapshot = fetch_market_snapshot(
        movers_count=args.movers_count,
        news_limit=args.news_count,
        min_market_cap=args.min_market_cap,
    )
    payload = build_digest(snapshot)
    markdown = payload["markdown"]

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown, encoding="utf-8")

    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
