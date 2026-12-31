# ExchangeRateBot

CLI tool that reads public board rates from Taiwanese banks and prints a comparison table.

- [English](README.md)
- [繁體中文](README.zh-TW.md)

## What it does

- Fetches Bank of Taiwan rates from the official CSV, with the HTML board as fallback
- Fetches SinoPac remittance rates from the official public feed used by its rate page
- Parses Cathay United Bank spot rates from the public billboard HTML
- Reports Chunghwa Post and CTBC as unavailable when the public page has no static quotes
- Filters by bank or currency, writes CSV, and logs to a file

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
| `--save` | Auto-named CSV |
| `--timeout` | HTTP timeout in seconds |
| `--quiet` | No terminal tables |
| `--verbose` | Detailed logs |
| `--log-level` | Log level |
| `--log-file` | Log file path |
| `--no-color` | Disable ANSI color |
| `--show-single` | Show comparison rows even for one bank |

Exit status is `0` when at least one selected bank returns rates, `1` on total failure, and `130` on interrupt.

## Banks

| Bank | Code | Source |
| --- | --- | --- |
| Bank of Taiwan | 004 | Official CSV / HTML board |
| SinoPac | 807 | Official public remittance feed |
| Cathay United Bank | 013 | Public billboard HTML |
| Chunghwa Post | 700 | Static page has no quotes |
| CTBC Bank | 822 | Public page may not return a table |

Always confirm rates on the bank site before trading.

## Security

- HTTPS only, TLS verification on, host allowlist, redirect host checks
- Uses a generic `Mozilla/5.0` User-Agent because some bank CDNs reject unknown clients
- Response size and timeout limits
- No API keys or bot tokens
- Dependencies pinned in `requirements.txt`

## Tests

```bash
python -m unittest discover -s tests -v
python main.py --help
```

Live smoke check (public Bank of Taiwan CSV, no secrets):

```bash
python main.py --banks taiwan --currencies USD --quiet --no-color
```

## License

MIT. See [LICENSE](LICENSE).
