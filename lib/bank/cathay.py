import re
from typing import List, Optional

from bs4 import BeautifulSoup

from lib.object import BankInfo, Currency, parse_rate


class CathayBank(BankInfo):
    def __init__(
        self,
        code: str = "013",
        name: str = "Cathay United Bank",
        url: str = "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/",
        timeout: float = 15.0,
    ) -> None:
        super().__init__(
            code,
            name,
            url,
            allowed_hosts={"www.cathaybk.com.tw"},
            timeout=timeout,
        )
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        try:
            html = self.fetch_url()
            self.currencies = self.parse_html(html)
        except Exception as exc:
            self.logger.warning("%s unable to retrieve exchange rate data: %s", self.name, exc)
            self.currencies = []

    @staticmethod
    def parse_html(content: str) -> List[Currency]:
        soup = BeautifulSoup(content, "html.parser")
        currencies: List[Currency] = []
        seen = set()

        for link in soup.find_all(attrs={"onclick": re.compile(r"getHistory\('[A-Z]{3}'\)")}):
            onclick = link.get("onclick") or ""
            match = re.search(r"getHistory\('([A-Z]{3})'\)", onclick)
            if not match:
                continue
            code = match.group(1)
            card = link.find_parent(class_=re.compile(r"rateCard|currency")) or link.parent
            table = None
            if card:
                table = card.find("table")
            if table is None:
                table = link.find_next("table")
            parsed = CathayBank._parse_spot_table(table) if table else None
            if not parsed or code in seen:
                continue
            buy, sell = parsed
            try:
                currencies.append(Currency(code, buy, sell))
                seen.add(code)
            except ValueError:
                continue
        return currencies

    @staticmethod
    def _parse_spot_table(table) -> Optional[tuple]:
        for row in table.find_all("tr"):
            text = row.get_text(" ", strip=True)
            if "即期匯率" not in text:
                continue
            cells = [parse_rate(cell.get_text(strip=True)) for cell in row.find_all("td")]
            numbers = [value for value in cells if value]
            if len(numbers) >= 2:
                return numbers[0], numbers[1]
        return None
