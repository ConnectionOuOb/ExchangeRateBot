import re
import bs4
from lib.object import BankInfo, Currency


class TaiwanBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "004",
        name: str = "Bank of Taiwan",
        url: str = "https://rate.bot.com.tw/xrt?Lang=zh-TW",
    ) -> None:
        super().__init__(code, name, url)

        self.currencies: list[Currency] = []
        self._parse_html()

    def _parse_html(self) -> None:
        content = self.fetch_url()

        soup = bs4.BeautifulSoup(content, "html.parser")

        table = soup.find("table", {"title": "牌告匯率"})
        if not table:
            return None

        tbody = table.find("tbody")
        if not tbody:
            return None

        for row in tbody.find_all("tr"):
            currency_cell = row.find("td", {"data-table": "幣別"})
            if not currency_cell:
                continue

            currency_text = currency_cell.get_text(strip=True)

            currency_match = re.search(r"\(([A-Z]{3})\)", currency_text)
            if not currency_match:
                continue
            currency_code = currency_match.group(1)

            spot_buy_cell = row.find("td", {"data-table": "本行即期買入"})
            spot_sell_cell = row.find("td", {"data-table": "本行即期賣出"})

            if not spot_buy_cell or not spot_sell_cell:
                cash_buy_cell = row.find("td", {"data-table": "本行現金買入"})
                cash_sell_cell = row.find("td", {"data-table": "本行現金賣出"})

                if not cash_buy_cell or not cash_sell_cell:
                    continue

                buy_rate = cash_buy_cell.get_text(strip=True)
                sell_rate = cash_sell_cell.get_text(strip=True)
            else:
                buy_rate = spot_buy_cell.get_text(strip=True)
                sell_rate = spot_sell_cell.get_text(strip=True)

            if buy_rate == "-" or sell_rate == "-" or not buy_rate or not sell_rate:
                continue

            try:
                buy_float = float(buy_rate)
                sell_float = float(sell_rate)

                currency = Currency(currency_code, buy_float, sell_float)
                self.currencies.append(currency)

            except ValueError:
                continue

        return None
