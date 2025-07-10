# Taiwan Bank Exchange Rate Bot

## 🌍 Language / 語言 / 言語

**📖 Read this in other languages:**
- [🇹🇼 繁體中文](../README.md)
- [🇨🇳 简体中文](zh-CN.md)
- [🇺🇸 English](en-US.md) *(Current)*
- [🇯🇵 日本語](ja-JP.md)

---

> **⚠️ Translation Notice | 翻譯聲明 | 翻訳に関する注意事項**
> 
> This documentation may include content translated by AI language models. The translations are provided for convenience and may not be perfectly accurate. For critical usage, please refer to the original Chinese version.
> 
> 此文檔可能包含AI語言模型翻譯的內容，翻譯僅供參考，可能不完全準確。關鍵用途請參考原始中文版本。本專案僅供非商業用途。
> 
> この文書にはAI言語モデルによる翻訳が含まれている可能性があります。翻訳は参考のためのものであり、完全に正確ではない可能性があります。重要な用途については、元の中国語版を参照してください。

---

A professional Python application for retrieving real-time foreign exchange rates from major Taiwanese banks. This bot automatically scrapes the latest exchange rate information from official bank websites and provides comprehensive rate analysis and comparison tools.

## Supported Banks

- 🏦 **Bank of Taiwan** (004) - Primary data source
- 🏦 **SinoPac Bank** (807) - Limited availability
- 🏦 **Cathay United Bank** (827) - Limited availability  
- 🏦 **Chunghwa Post** (700) - Limited availability
- 🏦 **CTBC Bank** (822) - Limited availability

## Key Features

- ✅ **Real-time Exchange Rates**: Automatic retrieval from multiple bank sources
- ✅ **Multi-Currency Support**: USD, EUR, JPY, GBP, HKD, AUD, CAD, CHF, SGD, and more
- ✅ **Rate Comparison**: Side-by-side comparison across banks
- ✅ **Statistical Analysis**: Success rates, coverage statistics, and performance metrics
- ✅ **Professional Output**: Clean, aligned terminal display with color coding
- ✅ **Export Functionality**: Save results to CSV format
- ✅ **Robust Error Handling**: Multiple fallback strategies for data retrieval
- ✅ **Configurable Logging**: Comprehensive logging with timestamps
- ✅ **Command-line Interface**: Flexible options for customized queries

## System Requirements

- **Python**: 3.7+
- **Required Dependencies**:
  - `requests` - HTTP client for web scraping
  - `beautifulsoup4` - HTML parsing and extraction
  - Standard library modules: `re`, `json`, `logging`, `argparse`

## Installation

1. **Clone the repository**:
```bash
git clone <repository-url>
cd ExchangeRateBot
```

2. **Install dependencies**:
```bash
pip install requests beautifulsoup4
```

3. **Run the application**:
```bash
python main.py
```

## Usage

### Basic Usage

Query all banks for all available currencies:
```bash
python main.py
```

### Advanced Usage

**Query specific banks**:
```bash
python main.py --banks taiwan sinopac
```

**Query specific currencies**:
```bash
python main.py --currencies USD EUR JPY
```

**Save results to file**:
```bash
python main.py --output exchange_rates.csv
```

**Quiet mode with automatic save**:
```bash
python main.py --quiet --save
```

**Verbose logging**:
```bash
python main.py --verbose --log-level DEBUG
```

### Command-line Options

| Option | Description |
|--------|-------------|
| `--banks` | Select specific banks to query |
| `--currencies` | Select specific currency codes |
| `--output` | Specify output file name |
| `--save` | Auto-save with timestamp |
| `--quiet` | Suppress terminal output |
| `--verbose` | Enable detailed logging |
| `--log-level` | Set logging level |
| `--log-file` | Specify log file |
| `--no-color` | Disable colored output |

## Sample Output

```
================================================================================
                           🏦 Bank Exchange Rate Query Results                                   
================================================================================
Query Time: 2025-01-10 14:47:35
┌─────────────────┬──────┬──────────┬───────────┬───────────┬────────┬─────────┐
│ Bank            │ Code │ Currency │ Buy Rate  │ Sell Rate │ Spread │ Spread% │
├─────────────────┼──────┼──────────┼───────────┼───────────┼────────┼─────────┤
│ Bank of Taiwan  │ 004  │ USD      │ 29.1850   │ 29.2850   │ 0.1000 │ 0.34%   │
│ Bank of Taiwan  │ 004  │ EUR      │ 34.1000   │ 34.5000   │ 0.4000 │ 1.17%   │
│ Bank of Taiwan  │ 004  │ JPY      │ 0.1978    │ 0.2018    │ 0.0040 │ 2.02%   │
│ SinoPac Bank    │ 807  │ N/A      │ N/A       │ N/A       │ N/A    │ N/A     │
│ Cathay United   │ 827  │ N/A      │ N/A       │ N/A       │ N/A    │ N/A     │
│ Chunghwa Post   │ 700  │ N/A      │ N/A       │ N/A       │ N/A    │ N/A     │
│ CTBC Bank       │ 822  │ N/A      │ N/A       │ N/A       │ N/A    │ N/A     │
└─────────────────┴──────┴──────────┴───────────┴───────────┴────────┴─────────┘

⚠️  Error Report
──────────────────────────────────────────────────
1. SinoPac Bank unable to retrieve exchange rate data
2. Cathay United Bank unable to retrieve exchange rate data
3. Chunghwa Post unable to retrieve exchange rate data
4. CTBC Bank unable to retrieve exchange rate data

📊 Statistics Summary
──────────────────────────────────────────────────
────────────────────── Statistical Information ──────────────────────
┌──────────────────────┬─────────────────────────────────────────────┐
│ Item                 │ Value                                       │
├──────────────────────┼─────────────────────────────────────────────┤
│ Total Banks          │ 5                                           │
│ Successful Banks     │ 1                                           │
│ Success Rate         │ 20.0%                                       │
│ Total Exchange Rates │ 14                                          │
│ Currency Types       │ 14                                          │
│ Supported Currencies │ USD, EUR, JPY, GBP, HKD, AUD, CAD, CHF     │
│                      │ SGD, SEK, NZD, THB, CNY, ZAR               │
└──────────────────────┴─────────────────────────────────────────────┘

Bank Success Rate [██████████                                        ] 20.0% (1/5)
```

## Project Structure

```
ExchangeRateBot/
├── main.py                    # Application entry point
├── lib/
│   ├── object.py             # Core classes (BankInfo, Currency)
│   └── bot/
│       ├── __init__.py       # Package initialization
│       ├── bot.py            # Main bot orchestration
│       ├── logger.py         # Enhanced logging system
│       ├── display.py        # Terminal output formatting
│       ├── statistics.py     # Data analysis and statistics
│       ├── file_handler.py   # File I/O operations
│       └── parser.py         # Command-line argument parsing
│   └── bank/
│       ├── taiwan.py         # Bank of Taiwan scraper (working)
│       ├── sinopac.py        # SinoPac Bank scraper (limited)
│       ├── cathay.py         # Cathay United Bank scraper (limited)
│       ├── post.py           # Chunghwa Post scraper (limited)
│       └── ctbc.py           # CTBC Bank scraper (limited)
├── README.md                 # Project documentation
└── .gitignore               # Git ignore patterns
```

## Technical Implementation

### Architecture Overview

The application follows a modular architecture with clear separation of concerns:

1. **Core Layer** (`lib/object.py`): Base classes and data models
2. **Scraping Layer** (`lib/bank/`): Bank-specific data extraction modules
3. **Business Logic** (`lib/bot/`): Application orchestration and processing
4. **Presentation Layer** (`lib/bot/display.py`): Output formatting and visualization

### Data Scraping Strategy

Each bank module implements multiple extraction strategies:

1. **Primary Method**: Direct API endpoint requests
2. **Secondary Method**: HTML table parsing
3. **Fallback Method**: Text pattern extraction
4. **Error Handling**: Graceful degradation with comprehensive logging

### Supported Currencies

| Currency | Code | Full Name |
|----------|------|-----------|
| 🇺🇸 | USD | US Dollar |
| 🇪🇺 | EUR | Euro |
| 🇯🇵 | JPY | Japanese Yen |
| 🇬🇧 | GBP | British Pound |
| 🇭🇰 | HKD | Hong Kong Dollar |
| 🇦🇺 | AUD | Australian Dollar |
| 🇨🇦 | CAD | Canadian Dollar |
| 🇨🇭 | CHF | Swiss Franc |
| 🇸🇬 | SGD | Singapore Dollar |
| 🇸🇪 | SEK | Swedish Krona |
| 🇳🇿 | NZD | New Zealand Dollar |
| 🇿🇦 | ZAR | South African Rand |
| 🇹🇭 | THB | Thai Baht |
| 🇨🇳 | CNY | Chinese Yuan |

## Current Status & Limitations

### Working Banks
- ✅ **Bank of Taiwan**: Fully operational with 14+ currencies

### Limited Availability Banks
- ⚠️ **SinoPac Bank**: Blocked by anti-scraping measures
- ⚠️ **Cathay United Bank**: Protected content requires JavaScript execution
- ⚠️ **Chunghwa Post**: Angular application with dynamic content loading
- ⚠️ **CTBC Bank**: Enhanced security measures prevent automated access

### Technical Challenges

Modern banking websites implement sophisticated protection mechanisms:
- **JavaScript Rendering**: Single-page applications requiring browser execution
- **Anti-Bot Protection**: CAPTCHA, rate limiting, and behavior analysis
- **Session Management**: Complex authentication and state management
- **Dynamic Content**: AJAX-loaded data and real-time updates

## Error Handling & Reliability

### Retry Mechanism
- Configurable retry attempts with exponential backoff
- Multiple extraction strategies per bank
- Graceful degradation on partial failures

### Logging System
- Timestamped log entries
- Configurable verbosity levels
- Comprehensive error tracking
- Performance metrics collection

### Data Validation
- Exchange rate range validation
- Currency code verification
- Numeric data type checking
- Missing data handling

## Development & Contributing

### Adding New Banks

To add support for a new bank:

1. Create a new module in `lib/bank/`
2. Inherit from `BankInfo` base class
3. Implement data extraction methods
4. Add bank configuration to `lib/bot/bot.py`
5. Update documentation

### Code Quality Standards

- Type hints for all public methods
- Comprehensive error handling
- Unit test coverage (recommended)
- PEP 8 compliance
- Clear documentation strings

## Troubleshooting

### Common Issues

**Q: Why do some banks return no data?**
A: Modern banking websites use sophisticated anti-scraping measures including JavaScript rendering, CAPTCHA protection, and session management that prevent automated access.

**Q: How accurate are the exchange rates?**
A: Data is retrieved directly from official bank websites. However, rates may vary slightly due to timing differences and should always be verified with the official bank source.

**Q: Can I add custom banks?**
A: Yes, follow the development guidelines above to create new bank modules.

## Legal & Compliance

### Disclaimer
- This application is for informational purposes only
- Exchange rates should be verified with official bank sources
- Users are responsible for compliance with website terms of service
- No warranty is provided for data accuracy or completeness

### Usage Guidelines
- Respect website rate limiting and terms of service
- Use data responsibly and ethically
- Do not overwhelm bank servers with excessive requests

## License

MIT License - see LICENSE file for details

## Version History

### v2.0.0 (Current)
- Complete English localization
- Enhanced logging system with timestamps
- Improved terminal output formatting
- Robust error handling and retry mechanisms
- Professional command-line interface
- Comprehensive documentation

### v1.0.0 (Legacy)
- Initial release with Chinese interface
- Basic multi-bank support
- Simple data extraction
- File export functionality

---

**Maintained by**: ExchangeRateBot Development Team
**Last Updated**: January 2025
**Status**: Active Development 