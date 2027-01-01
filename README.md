# ExchangeRateBot

CLI tool that reads public board rates from Taiwanese banks and prints a comparison table.

- [English](README.md)
- [繁體中文](README.zh-TW.md)
- [English details](doc/en-US.md)
- [繁體中文說明](doc/zh-TW.md)
- [日本語](doc/ja-JP.md)

## What it does

- Fetches Bank of Taiwan rates from the official CSV, with the HTML board as fallback
- Fetches SinoPac remittance rates from the official public JSONP/JSON feed used by its rate page
- Parses Cathay United Bank spot rates from the public billboard HTML
- Reports Chunghwa Post and CTBC as unavailable when the public page has no static quotes
- Filters by bank or currency, writes CSV, and logs to a file when `--log-file` is set

Quotes are stored as `Decimal` values. If a currency has no spot quote, the parser falls back to the cash quote. Query timestamps use Taiwan time (UTC+8).

This project does not bypass bot protection, log in to bank sites, or submit transactions.

## Requirements

- Python 3.11+
- Network access to the allowlisted bank hosts

## Install

```bash
git clone https://github.com/ConnectionOuOb/ExchangeRateBot.git
cd ExchangeRateBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py
python main.py --banks taiwan sinopac cathay
python main.py --currencies USD EUR JPY
python main.py --output rates.csv
python main.py --quiet --save
python main.py --verbose --log-level DEBUG --log-file logs/bot.log
```

| Option | Description |
| --- | --- |
| `--banks` | `taiwan`, `sinopac`, `cathay`, `post`, `ctbc` |
| `--currencies` | ISO currency codes |
| `--output` | CSV path |
| `--save` | Auto-named CSV using a UTC+8 timestamp |
| `--timeout` | HTTP timeout in seconds (greater than 0, at most 60; default 15) |
| `--quiet` | No terminal tables |
| `--verbose` | Detailed logs |
| `--log-level` | Log level |
| `--log-file` | Log file path |
| `--no-color` | Disable ANSI color |
| `--show-single` | Show comparison rows even for one bank |

`--output` and `--save` cannot be used together. Exit status is `0` when at least one selected bank returns rates, `1` on total failure or a failed save, and `130` on interrupt.

## Banks

| Bank | Code | Source |
| --- | --- | --- |
| Bank of Taiwan | 004 | Official CSV / HTML board |
| SinoPac | 807 | Official public remittance feed |
| Cathay United Bank | 013 | Public billboard HTML |
| Chunghwa Post | 700 | Static page has no quotes |
| CTBC Bank | 822 | Public page may not return a table |

A bank source can be temporarily unavailable during maintenance. Always confirm rates on the bank site before trading.

## Security

- HTTPS only, TLS verification on, host allowlist, redirect host checks
- Uses a generic `Mozilla/5.0` User-Agent because some bank CDNs reject unknown clients
- Response size and timeout limits; client errors such as HTTP 404 are not retried
- CSV exports neutralize spreadsheet formula prefixes
- No API keys or bot tokens
- Direct and transitive dependencies are pinned with hashes in `requirements.txt`

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m mypy main.py lib tests
python main.py --help
```

Live smoke check (public Bank of Taiwan CSV, no secrets):

```bash
python main.py --banks taiwan --currencies USD --quiet --no-color
```

## License

MIT. See [LICENSE](LICENSE).
