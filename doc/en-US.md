# ExchangeRateBot

English documentation for the command-line board-rate tool.

- [Project README](../README.md)
- [繁體中文](zh-TW.md)
- [日本語](ja-JP.md)

## Purpose

ExchangeRateBot downloads public foreign-exchange board rates quoted in New Taiwan dollars and prints a comparison table. It is a local CLI. It does not place trades, sign in to online banking, or bypass bot protection.

## Supported sources

| Bank | Code | How rates are read |
| --- | --- | --- |
| Bank of Taiwan | 004 | `https://rate.bot.com.tw/xrt/flcsv/0/day`, then `https://rate.bot.com.tw/xrt?Lang=zh-TW` |
| SinoPac | 807 | Public remittance feed on `mma.sinopac.com` |
| Cathay United Bank | 013 | Public billboard HTML |
| Chunghwa Post | 700 | Official page is a JavaScript client; static HTML has no quotes |
| CTBC Bank | 822 | Public page may be blocked or lack a static table |

Bank of Taiwan CSV columns used by the parser:

- column 0: currency code
- column 2: cash buy
- column 3: spot buy
- column 12: cash sell
- column 13: spot sell

The parser prefers spot quotes and falls back to cash quotes when the spot value is missing, `-`, or `0`.

Cathay parsing reads the spot row (`即期匯率`) inside each `cubre-o-rateCard` block. The bank code is `013`.

SinoPac parsing accepts JSONP (`genREMITResult(...)`) and JSON POST payloads. An HTML maintenance notice is treated as no quotes.

## Installation

```bash
git clone https://github.com/ConnectionOuOb/ExchangeRateBot.git
cd ExchangeRateBot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.11 or newer is required.

## Commands

```bash
python main.py
python main.py --banks taiwan sinopac cathay
python main.py --currencies USD EUR JPY IDR
python main.py --output rates.csv
python main.py --quiet --save
python main.py --timeout 20 --no-color
python main.py --verbose --log-level DEBUG --log-file logs/bot.log
python main.py --show-single --banks taiwan --currencies USD
```

| Option | Meaning |
| --- | --- |
| `-b`, `--banks` | One or more of `taiwan`, `sinopac`, `cathay`, `post`, `ctbc`. Default: all |
| `-c`, `--currencies` | Three-letter ISO codes. Input is uppercased |
| `-o`, `--output` | Write CSV to this path |
| `-s`, `--save` | Write `exchange_rates_YYYYMMDD_HHMMSS.csv` using UTC+8 |
| `--timeout` | Seconds per HTTP request. Must be `> 0` and `<= 60`. Default `15` |
| `-q`, `--quiet` | Suppress tables and most console messages |
| `-v`, `--verbose` | Detailed log format |
| `--log-level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `--log-file` | Write logs to this file. No log file is created unless this option is set |
| `--no-color` | Disable ANSI colors |
| `--show-single` | Include comparison rows when only one bank quoted a currency |

`--output` and `--save` are mutually exclusive.

## Output

The results table shows bank buy rate, bank sell rate, spread, and spread percentage. Small quotes such as IDR `0.00138` keep their published precision.

Comparison view:

- best buy rate: highest bank buy price
- best sell rate: lowest bank sell price

These labels follow the bank board: buy is the bank buying foreign currency, sell is the bank selling foreign currency.

CSV files contain query metadata, one row per bank/currency, summary counts, and any error messages. Cells that start with `=`, `+`, `-`, `@`, tab, or CR are prefixed with `'` so spreadsheet software does not treat them as formulas.

All displayed query times and log timestamps use Taiwan time (UTC+8).

## Exit status

| Code | Meaning |
| --- | --- |
| 0 | At least one selected bank returned rates, and CSV save succeeded if requested |
| 1 | No selected bank returned rates, argument handling failed after start, or CSV save failed |
| 2 | `argparse` rejected the command line |
| 130 | Interrupted with Ctrl+C |

## Security controls

- Only `https://` URLs are fetched
- TLS certificates are verified
- Hosts must be on the per-bank allowlist, including redirect targets
- URLs with credentials or ports other than 443 are rejected
- Responses larger than 2 MiB are rejected
- HTTP 404, 403, 202, and other non-retryable statuses fail immediately
- Timeouts, HTTP 429, and HTTP 5xx are retried with backoff
- Dependencies, including transitive packages, are pinned with hashes in `requirements.txt`

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m compileall -q main.py lib tests
```

Unit tests mock HTTP. They do not call bank sites and do not use secrets.

## License

MIT. See [LICENSE](../LICENSE).
