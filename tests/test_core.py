import io
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace

from lib.bank.cathay import CathayBank
from lib.bank.sinopac import SinopacBank
from lib.bank.taiwan import TaiwanBank
from lib.bot.parser import create_parser
from lib.bot.statistics import StatisticsManager
from lib.object import Currency, UnsafeURLError, validate_fetch_url


FIXTURES = Path(__file__).resolve().parent / "fixtures"


class CurrencyTests(unittest.TestCase):
    def test_rejects_invalid_code(self):
        with self.assertRaises(ValueError):
            Currency("US", 1.0, 1.1)

    def test_rejects_non_positive_rate(self):
        with self.assertRaises(ValueError):
            Currency("USD", 0, 1.1)


class ParserTests(unittest.TestCase):
    def test_rejects_bad_currency_flag(self):
        parser = create_parser()
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["--currencies", "US"])

    def test_accepts_currency_flag(self):
        parser = create_parser()
        args = parser.parse_args(["--currencies", "usd", "jpy"])
        self.assertEqual(args.currencies, ["USD", "JPY"])


class AllowlistTests(unittest.TestCase):
    def test_rejects_http(self):
        with self.assertRaises(UnsafeURLError):
            validate_fetch_url("http://rate.bot.com.tw/xrt", {"rate.bot.com.tw"})

    def test_rejects_foreign_host(self):
        with self.assertRaises(UnsafeURLError):
            validate_fetch_url("https://example.com/", {"rate.bot.com.tw"})

    def test_accepts_https_allowlisted_host(self):
        url = validate_fetch_url(
            "https://rate.bot.com.tw/xrt/flcsv/0/day", {"rate.bot.com.tw"}
        )
        self.assertTrue(url.startswith("https://"))


class BankParserTests(unittest.TestCase):
    def test_taiwan_csv(self):
        content = (FIXTURES / "bot_day.csv").read_text(encoding="utf-8")
        currencies = {item.name: item for item in TaiwanBank.parse_csv(content)}
        self.assertEqual(currencies["USD"].buy_rate, 33.025)
        self.assertEqual(currencies["JPY"].sell_rate, 0.2064)
        self.assertEqual(currencies["ZAR"].buy_rate, 1.791)

    def test_sinopac_jsonp(self):
        content = (FIXTURES / "sinopac.jsonp").read_text(encoding="utf-8")
        currencies = {item.name: item for item in SinopacBank.parse_jsonp(content)}
        self.assertEqual(currencies["USD"].buy_rate, 33.055)
        self.assertEqual(currencies["JPY"].sell_rate, 0.206)

    def test_cathay_html(self):
        content = (FIXTURES / "cathay.html").read_text(encoding="utf-8")
        currencies = {item.name: item for item in CathayBank.parse_html(content)}
        self.assertEqual(currencies["USD"].buy_rate, 33.01)
        self.assertEqual(currencies["JPY"].sell_rate, 0.206)


class StatisticsTests(unittest.TestCase):
    def test_filter_updates_success_count(self):
        manager = StatisticsManager()
        manager.initialize_banks_count(1)
        bank = SimpleNamespace(
            currencies=[Currency("USD", 33.0, 33.2), Currency("JPY", 0.2, 0.21)]
        )
        manager.add_bank_data(bank, "Bank of Taiwan", "004")
        manager.filter_currencies(["EUR"])
        manager.update_total_rates([SimpleNamespace(currencies=[])])
        stats = manager.get_statistics()
        self.assertEqual(stats["successful_banks"], 0)
        self.assertEqual(stats["total_rates"], 0)


if __name__ == "__main__":
    unittest.main()
