#!/usr/bin/env python3

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "lib"))

from lib.bot import ExchangeRateBot, create_parser


def main():
    parser = create_parser()
    args = parser.parse_args()

    bot = ExchangeRateBot(args)
    bot.run()


if __name__ == "__main__":
    main()
