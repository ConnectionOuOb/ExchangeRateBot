from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import requests
from lib.bank.cathay import CathayBank
from lib.bank.sinopac import SinopacBank
from lib.bank.taiwan import TaiwanBank
from lib.bot.file_handler import FileHandler
from lib.bot.parser import create_parser
from lib.bot.statistics import StatisticsManager
from lib.clock import TAIPEI_TZ, now_taipei
from lib.object import (
    BankInfo,
    Currency,
    NonRetryableHTTPError,
    UnsafeURLError,
    csv_safe,
    decode_response_body,
    format_rate,
    parse_rate,
    validate_fetch_url,
    validate_timeout,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_rejects_invalid_code():
    with pytest.raises(ValueError):
        Currency("US", "1.0", "1.1")


def test_rejects_non_positive_rate():
    with pytest.raises(ValueError):
        Currency("USD", "0", "1.1")


def test_parse_rate_uses_decimal_and_keeps_small_quotes():
    assert parse_rate("0.00138") == Decimal("0.00138")
    assert parse_rate("1,234.5600") == Decimal("1234.5600")
    assert parse_rate("-") is None
    assert parse_rate("USD 33.02") is None
    assert parse_rate("33.02abc") is None
    assert format_rate(Decimal("0.00138")) == "0.00138"
    assert format_rate(Decimal("33.025")) == "33.0250"
    currency = Currency("IDR", "0.00138", "0.00208")
    assert currency.buy_rate == Decimal("0.00138")
    assert currency.spread == Decimal("0.00070")


def test_parser_rejects_bad_currency_flag():
    parser = create_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--currencies", "US"])


def test_parser_accepts_currency_flag():
    parser = create_parser()
    args = parser.parse_args(["--currencies", "usd", "jpy"])
    assert args.currencies == ["USD", "JPY"]


def test_parser_rejects_invalid_timeout():
    parser = create_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--timeout", "0"])
    with pytest.raises(SystemExit):
        parser.parse_args(["--timeout", "120"])
    args = parser.parse_args(["--timeout", "15"])
    assert args.timeout == 15.0


def test_validate_timeout_bounds():
    assert validate_timeout(15) == 15.0
    with pytest.raises(ValueError):
        validate_timeout(0)
    with pytest.raises(ValueError):
        validate_timeout(61)


def test_rejects_http():
    with pytest.raises(UnsafeURLError):
        validate_fetch_url("http://rate.bot.com.tw/xrt", {"rate.bot.com.tw"})


def test_rejects_foreign_host():
    with pytest.raises(UnsafeURLError):
        validate_fetch_url("https://example.com/", {"rate.bot.com.tw"})


def test_rejects_credentials_and_odd_ports():
    with pytest.raises(UnsafeURLError):
        validate_fetch_url("https://user:pass@rate.bot.com.tw/xrt", {"rate.bot.com.tw"})
    with pytest.raises(UnsafeURLError):
        validate_fetch_url("https://rate.bot.com.tw:8443/xrt", {"rate.bot.com.tw"})


def test_accepts_https_allowlisted_host():
    url = validate_fetch_url(
        "https://rate.bot.com.tw/xrt/flcsv/0/day", {"rate.bot.com.tw"}
    )
    assert url.startswith("https://")


def test_taiwan_csv():
    content = (FIXTURES / "bot_day.csv").read_text(encoding="utf-8")
    currencies = {item.name: item for item in TaiwanBank.parse_csv(content)}
    assert currencies["USD"].buy_rate == Decimal("33.02500")
    assert currencies["JPY"].sell_rate == Decimal("0.20640")
    assert currencies["ZAR"].buy_rate == Decimal("1.79100")


def test_taiwan_csv_falls_back_to_cash_when_spot_is_zero():
    content = (FIXTURES / "bot_day.csv").read_text(encoding="utf-8")
    extra = (
        content
        + "PHP,本行買入,0.44850,0.00000,0,0,0,0,0,0,0,"
        + "本行賣出,0.58050,0.00000,0,0,0,0,0,0,0\n"
    )
    currencies = {item.name: item for item in TaiwanBank.parse_csv(extra)}
    assert currencies["PHP"].buy_rate == Decimal("0.44850")
    assert currencies["PHP"].sell_rate == Decimal("0.58050")


def test_taiwan_html_spot_and_cash_fallback():
    content = (FIXTURES / "bot_board.html").read_text(encoding="utf-8")
    currencies = {item.name: item for item in TaiwanBank.parse_html(content)}
    assert currencies["USD"].buy_rate == Decimal("33.025")
    assert currencies["IDR"].buy_rate == Decimal("0.00138")
    assert currencies["KRW"].sell_rate == Decimal("0.02704")


def test_sinopac_jsonp():
    content = (FIXTURES / "sinopac.jsonp").read_text(encoding="utf-8")
    currencies = {item.name: item for item in SinopacBank.parse_jsonp(content)}
    assert currencies["USD"].buy_rate == Decimal("33.0550")
    assert currencies["JPY"].sell_rate == Decimal("0.2060")


def test_sinopac_html_notice_is_not_parsed_as_rates():
    content = (FIXTURES / "sinopac_notice.html").read_text(encoding="utf-8")
    assert SinopacBank.parse_payload(content) == []


def test_cathay_html():
    content = (FIXTURES / "cathay.html").read_text(encoding="utf-8")
    currencies = {item.name: item for item in CathayBank.parse_html(content)}
    assert currencies["USD"].buy_rate == Decimal("33.01")
    assert currencies["JPY"].sell_rate == Decimal("0.206")


def test_cathay_does_not_borrow_the_next_card_table():
    content = (FIXTURES / "cathay_cards.html").read_text(encoding="utf-8")
    currencies = {item.name: item for item in CathayBank.parse_html(content)}
    assert currencies["USD"].buy_rate == Decimal("33.0100")
    assert currencies["USD"].sell_rate == Decimal("33.2100")
    assert currencies["JPY"].buy_rate == Decimal("0.2008")
    assert currencies["JPY"].sell_rate == Decimal("0.2058")


def test_filter_updates_success_count():
    manager = StatisticsManager()
    manager.initialize_banks_count(1)
    bank = SimpleNamespace(
        currencies=[Currency("USD", "33.0", "33.2"), Currency("JPY", "0.2", "0.21")]
    )
    manager.add_bank_data(bank, "Bank of Taiwan", "004")
    manager.filter_currencies(["EUR"])
    manager.update_total_rates([SimpleNamespace(currencies=[])])
    stats = manager.get_statistics()
    assert stats["successful_banks"] == 0
    assert stats["total_rates"] == 0


def test_csv_formula_injection_is_neutralized():
    assert csv_safe("=CMD()") == "'=CMD()"
    assert csv_safe("+1+1") == "'+1+1"
    assert csv_safe("Bank of Taiwan") == "Bank of Taiwan"


def test_file_handler_writes_decimal_rates(tmp_path):
    output = tmp_path / "rates.csv"
    args = SimpleNamespace(
        output=str(output),
        save=False,
        banks=["taiwan"],
        currencies=["IDR"],
        quiet=True,
    )
    bank = SimpleNamespace(
        name="Bank of Taiwan",
        code="004",
        url="https://rate.bot.com.tw/xrt?Lang=zh-TW",
        currencies=[Currency("IDR", "0.00138", "0.00208")],
    )
    stats = {
        "total_banks": 1,
        "successful_banks": 1,
        "total_rates": 1,
        "currency_count": 1,
        "available_currencies": ["IDR"],
        "errors": ["=HYPERLINK()"],
    }
    assert FileHandler(args).save_results_to_file([bank], stats) is True
    text = output.read_text(encoding="utf-8")
    assert "0.00138" in text
    assert "0.00208" in text
    assert "'=HYPERLINK()" in text
    assert "UTC+8" in text


def test_taipei_clock_is_utc_plus_eight():
    now = now_taipei()
    assert now.tzinfo == TAIPEI_TZ
    assert now.utcoffset().total_seconds() == 8 * 3600


def test_decode_utf8_sig_csv_when_requests_guesses_latin1():
    response = requests.Response()
    response.status_code = 200
    response.headers["Content-Type"] = "text/csv"
    response._content = "幣別,匯率\nUSD,本行買入\n".encode("utf-8-sig")
    response.encoding = "ISO-8859-1"
    text = decode_response_body(response)
    assert text.startswith("幣別")
    assert "USD" in text


class DummyBank(BankInfo):
    def __init__(self):
        super().__init__(
            "004",
            "Dummy",
            "https://rate.bot.com.tw/xrt",
            allowed_hosts={"rate.bot.com.tw"},
            timeout=1,
        )


def _response(status=200, body=b"ok", headers=None, url="https://rate.bot.com.tw/xrt"):
    response = requests.Response()
    response.status_code = status
    response._content = body
    response.headers = requests.structures.CaseInsensitiveDict(
        headers or {"Content-Type": "text/plain; charset=utf-8"}
    )
    response.url = url
    response.reason = "OK" if status == 200 else "Error"
    response.encoding = "utf-8"
    return response


def test_http_404_is_not_retried():
    bank = DummyBank()
    calls = {"count": 0}

    def fake_request(method, url, **kwargs):
        calls["count"] += 1
        response = _response(status=404, body=b"missing")
        response.iter_content = lambda chunk_size=65536: [b"missing"]
        return response

    with patch.object(bank.session, "request", side_effect=fake_request), patch(
        "lib.object.time.sleep"
    ) as sleeper:
        with pytest.raises(NonRetryableHTTPError):
            bank.fetch_url()
    assert calls["count"] == 1
    sleeper.assert_not_called()
    bank.close()


def test_redirect_to_foreign_host_is_blocked():
    bank = DummyBank()

    def fake_request(method, url, **kwargs):
        response = _response(
            status=302,
            body=b"",
            headers={"Location": "https://evil.example/steal"},
        )
        response.headers["Location"] = "https://evil.example/steal"
        return response

    with patch.object(bank.session, "request", side_effect=fake_request):
        with pytest.raises(UnsafeURLError):
            bank.fetch_url()
    bank.close()


def test_response_size_limit():
    bank = DummyBank()

    def fake_request(method, url, **kwargs):
        response = _response(status=200, body=b"")
        response.iter_content = lambda chunk_size=65536: [b"x" * (2 * 1024 * 1024 + 1)]
        return response

    with patch.object(bank.session, "request", side_effect=fake_request):
        with pytest.raises(NonRetryableHTTPError):
            bank.fetch_url()
    bank.close()


def test_taiwan_csv_fetch_falls_back_to_html():
    csv_error = requests.HTTPError("CSV down")
    html = (FIXTURES / "bot_board.html").read_text(encoding="utf-8")

    def fake_fetch(self, url=None, method="GET", **kwargs):
        target = url or self.url
        if "flcsv" in target:
            raise csv_error
        return html

    with patch.object(TaiwanBank, "fetch_url", fake_fetch):
        bank = TaiwanBank(timeout=1)
    names = {item.name for item in bank.currencies}
    assert names == {"USD", "IDR", "KRW"}
    bank.close()
