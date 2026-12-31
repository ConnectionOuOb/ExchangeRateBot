#!/usr/bin/env python3
"""ExchangeRateBot entry point."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lib.bot import ExchangeRateBot, create_parser


def main() -> int:
    parser = create_parser()
    args = parser.parse_args()
    bot = ExchangeRateBot(args)
    return bot.run()


if __name__ == "__main__":
    sys.exit(main())
