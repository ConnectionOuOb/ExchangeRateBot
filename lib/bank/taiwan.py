import csv
import io
import re
from decimal import Decimal
from typing import List, Optional

import bs4

from lib.object import BankInfo, Currency, parse_rate

CSV_URL = "https://rate.bot.com.tw/xrt/flcsv/0/day"
HTML_URL = "https://rate.bot.com.tw/xrt?Lang=zh-TW"


class TaiwanBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "004",
        name: str = "Bank of Taiwan",
        url: str = HTML_URL,
        timeout: float = 15.0,
    ) -> None:
        super().__init__(
            code,
            name,
            url,
            allowed_hosts={"rate.bot.com.tw"},
            timeout=timeout,
        )
        self.currencies: list[Currency] = []
        self._load_rates()

    def _load_rates(self) -> None:
        try:
            csv_text = self.fetch_url(CSV_URL)
            parsed = self.parse_csv(csv_text)
            if parsed:
                self.currencies = parsed
                return
        except Exception as exc:
            self.logger.warning("Bank of Taiwan CSV fetch failed: %s", exc)

        try:
            html = self.fetch_url(HTML_URL)
            self.currencies = self.parse_html(html)
        except Exception as exc:
            self.logger.warning("Bank of Taiwan HTML fetch failed: %s", exc)
            self.currencies = []

    @staticmethod
    def parse_csv(content: str) -> List[Currency]:
        currencies: List[Currency] = []
        reader = csv.reader(io.StringIO(content.lstrip("\ufeff")))
        rows = list(reader)
        if not rows:
            return currencies

        for row in rows[1:]:
            if len(row) < 14:
                continue
            code = row[0].strip().upper()
            if len(code) != 3 or not code.isalpha():
                continue
            spot_buy = parse_rate(row[3])
            cash_buy = parse_rate(row[2])
            spot_sell = parse_rate(row[13])
            cash_sell = parse_rate(row[12])
            buy = spot_buy or cash_buy
            sell = spot_sell or cash_sell
            if buy is None or sell is None:
                continue
            try:
                currencies.append(Currency(code, buy, sell))
            except ValueError:
                continue
        return currencies

    @staticmethod
    def parse_html(content: str) -> List[Currency]:
        currencies: List[Currency] = []
        soup = bs4.BeautifulSoup(content, "html.parser")
        table = soup.find("table", {"title": "牌告匯率"})
        if not table:
            return currencies

        tbody = table.find("tbody") or table
        for row in tbody.find_all("tr"):
            currency_cell = row.find("td", {"data-table": "幣別"})
            if not currency_cell:
                continue

            currency_text = currency_cell.get_text(strip=True)
            currency_match = re.search(r"\(([A-Z]{3})\)", currency_text)
            if not currency_match:
                continue
            currency_code = currency_match.group(1)

            buy_rate = TaiwanBank._cell_rate(row, "本行即期買入") or TaiwanBank._cell_rate(
                row, "本行現金買入"
            )
            sell_rate = TaiwanBank._cell_rate(row, "本行即期賣出") or TaiwanBank._cell_rate(
                row, "本行現金賣出"
            )
            if buy_rate is None or sell_rate is None:
                continue
            try:
                currencies.append(Currency(currency_code, buy_rate, sell_rate))
            except ValueError:
                continue
        return currencies

    @staticmethod
    def _cell_rate(row, label: str) -> Optional[Decimal]:
        cell = row.find("td", {"data-table": label})
        if not cell:
            return None
        return parse_rate(cell.get_text(strip=True))
