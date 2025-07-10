import re
import bs4
import requests
import json
from lib.object import BankInfo, Currency


class PostBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "700",
        name: str = "中華郵政",
        url: str = "https://freeipost.post.gov.tw/pstacce/query2.html",
    ) -> None:
        super().__init__(code, name, url)

        self.currencies: list[Currency] = []
        self._parse_html()

    def _parse_html(self) -> None:
        if not self._try_direct_api():
            content = self.fetch_url()
            soup = bs4.BeautifulSoup(content, "html.parser")
            self._extract_angular_data(soup)

        if not self.currencies:
            self._try_alternative_sources()

    def _try_direct_api(self) -> bool:
        try:
            api_endpoints = [
                "https://freeipost.post.gov.tw/pstacce/EB060300.do",
                "https://freeipost.post.gov.tw/api/currency/rates",
                "https://freeipost.post.gov.tw/pstacce/exchangeRate.json",
            ]

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Referer": self.url,
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
            }

            for endpoint in api_endpoints:
                try:
                    response = requests.get(endpoint, headers=headers)
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            if self._parse_api_response(data):
                                return True
                        except json.JSONDecodeError:
                            continue
                except Exception:
                    continue

            return False

        except Exception as e:
            print(f"郵政銀行API嘗試失敗: {e}")
            return False

    def _parse_api_response(self, data) -> bool:
        found_any = False

        if isinstance(data, dict):
            for key, value in data.items():
                if "rate" in key.lower() or "exchange" in key.lower():
                    if isinstance(value, dict):
                        found_any |= self._extract_rates_from_dict(value)
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, dict):
                                found_any |= self._extract_rates_from_dict(item)

        return found_any

    def _extract_rates_from_dict(self, data: dict) -> bool:
        found_any = False

        currency_patterns = {
            "USD": ["US", "USD", "DOLLAR"],
            "HKD": ["HK", "HKD", "HONGKONG"],
            "JPY": ["JP", "JPY", "YEN", "JAPAN"],
            "EUR": ["EU", "EUR", "EURO"],
            "CNY": ["CN", "CNY", "RMB", "YUAN"],
        }

        for currency_code, patterns in currency_patterns.items():
            for pattern in patterns:
                buy_keys = [
                    f"PAY_RATE_{pattern}",
                    f"BUY_RATE_{pattern}",
                    f"{pattern}_BUY",
                ]
                sell_keys = [
                    f"ISSUE_RATE_{pattern}",
                    f"SELL_RATE_{pattern}",
                    f"{pattern}_SELL",
                ]

                buy_rate = None
                sell_rate = None

                for key in buy_keys:
                    if key in data:
                        buy_rate = data[key]
                        break

                for key in sell_keys:
                    if key in data:
                        sell_rate = data[key]
                        break

                if buy_rate and sell_rate:
                    try:
                        buy_float = float(buy_rate)
                        sell_float = float(sell_rate)

                        if buy_float > 0 and sell_float > 0:
                            if not any(
                                c.name == currency_code for c in self.currencies
                            ):
                                currency = Currency(
                                    currency_code, buy_float, sell_float
                                )
                                self.currencies.append(currency)
                                found_any = True
                    except ValueError:
                        continue

        return found_any

    def _extract_angular_data(self, soup: bs4.BeautifulSoup) -> None:
        scripts = soup.find_all("script")

        for script in scripts:
            if script.string:
                script_content = script.string

                if any(
                    keyword in script_content
                    for keyword in ["outputVO", "controller", "ng-app"]
                ):
                    self._parse_script_content(script_content)

        self._extract_from_template(soup)

    def _parse_script_content(self, script_content: str) -> None:
        currency_mappings = {
            "USD": ["PAY_RATE_US", "ISSUE_RATE_US"],
            "HKD": ["PAY_RATE_HK", "ISSUE_RATE_HK"],
            "JPY": ["PAY_RATE_JP", "ISSUE_RATE_JP"],
            "EUR": ["PAY_RATE_EU", "ISSUE_RATE_EU"],
            "CNY": ["PAY_RATE_CN", "ISSUE_RATE_CN"],
        }

        for currency_code, (buy_key, sell_key) in currency_mappings.items():
            buy_patterns = [
                rf'{buy_key}["\']?\s*[:=]\s*["\']?([0-9.]+)',
                rf'"{buy_key}"\s*:\s*"?([0-9.]+)"?',
                rf"'{buy_key}'\s*:\s*'?([0-9.]+)'?",
            ]

            sell_patterns = [
                rf'{sell_key}["\']?\s*[:=]\s*["\']?([0-9.]+)',
                rf'"{sell_key}"\s*:\s*"?([0-9.]+)"?',
                rf"'{sell_key}'\s*:\s*'?([0-9.]+)'?",
            ]

            buy_rate = None
            sell_rate = None

            for pattern in buy_patterns:
                match = re.search(pattern, script_content)
                if match:
                    buy_rate = match.group(1)
                    break

            for pattern in sell_patterns:
                match = re.search(pattern, script_content)
                if match:
                    sell_rate = match.group(1)
                    break

            if buy_rate and sell_rate:
                try:
                    buy_float = float(buy_rate)
                    sell_float = float(sell_rate)

                    if buy_float > 0 and sell_float > 0:
                        if not any(c.name == currency_code for c in self.currencies):
                            currency = Currency(currency_code, buy_float, sell_float)
                            self.currencies.append(currency)
                except ValueError:
                    continue

    def _extract_from_template(self, soup: bs4.BeautifulSoup) -> None:
        table = soup.find("table", {"id": "css_table1"})
        if table:
            rows = table.find_all("tr")

            currency_mapping = {
                "USD": ["LB_USD", "PAY_RATE_US", "ISSUE_RATE_US"],
                "HKD": ["LB_HKD", "PAY_RATE_HK", "ISSUE_RATE_HK"],
                "JPY": ["LB_JPY", "PAY_RATE_JP", "ISSUE_RATE_JP"],
                "EUR": ["LB_EUR", "PAY_RATE_EU", "ISSUE_RATE_EU"],
                "CNY": ["LB_CNY", "PAY_RATE_CN", "ISSUE_RATE_CN"],
            }

            for row in rows:
                cells = row.find_all("td")
                if len(cells) >= 5:
                    first_cell = cells[0].get_text(strip=True)

                    for currency_code, identifiers in currency_mapping.items():
                        if any(id in first_cell for id in identifiers):
                            try:
                                buy_cell = cells[1] if len(cells) > 1 else None
                                sell_cell = cells[3] if len(cells) > 3 else None

                                if buy_cell and sell_cell:
                                    buy_text = buy_cell.get_text(strip=True)
                                    sell_text = sell_cell.get_text(strip=True)

                                    buy_text = re.sub(r"\{\{.*?\}\}", "", buy_text)
                                    sell_text = re.sub(r"\{\{.*?\}\}", "", sell_text)

                                    if (
                                        buy_text
                                        and sell_text
                                        and buy_text != "未經辦"
                                        and sell_text != "未經辦"
                                    ):
                                        buy_float = float(buy_text)
                                        sell_float = float(sell_text)

                                        if buy_float > 0 and sell_float > 0:
                                            if not any(
                                                c.name == currency_code
                                                for c in self.currencies
                                            ):
                                                currency = Currency(
                                                    currency_code, buy_float, sell_float
                                                )
                                                self.currencies.append(currency)
                            except (ValueError, IndexError):
                                continue

    def _try_alternative_sources(self) -> None:
        alternative_urls = [
            "https://www.post.gov.tw/post/internet/Postal/index.jsp?ID=190103",
            "https://freeipost.post.gov.tw/pstacce/query.html",
        ]

        for url in alternative_urls:
            try:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                }

                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    soup = bs4.BeautifulSoup(response.text, "html.parser")
                    self._parse_alternative_page(soup)

                    if self.currencies:
                        break

            except Exception as e:
                print(f"替代來源 {url} 失敗: {e}")
                continue

        if not self.currencies:
            print("郵政銀行匯率資料無法取得")

    def _parse_alternative_page(self, soup: bs4.BeautifulSoup) -> None:
        tables = soup.find_all("table")

        for table in tables:
            table_text = table.get_text()
            if any(
                keyword in table_text
                for keyword in ["匯率", "買入", "賣出", "USD", "EUR"]
            ):
                rows = table.find_all("tr")

                for row in rows:
                    cells = row.find_all(["td", "th"])
                    if len(cells) >= 3:
                        try:
                            currency_text = cells[0].get_text(strip=True)
                            currency_match = re.search(r"([A-Z]{3})", currency_text)

                            if currency_match:
                                currency_code = currency_match.group(1)

                                buy_rate_text = cells[1].get_text(strip=True)
                                sell_rate_text = (
                                    cells[2].get_text(strip=True)
                                    if len(cells) > 2
                                    else ""
                                )

                                if len(cells) == 2:
                                    sell_rate_text = buy_rate_text
                                    buy_rate_text = cells[0].get_text(strip=True)

                                if buy_rate_text and sell_rate_text:
                                    buy_match = re.search(r"([0-9.]+)", buy_rate_text)
                                    sell_match = re.search(r"([0-9.]+)", sell_rate_text)

                                    if buy_match and sell_match:
                                        buy_float = float(buy_match.group(1))
                                        sell_float = float(sell_match.group(1))

                                        if buy_float > 0 and sell_float > 0:
                                            if not any(
                                                c.name == currency_code
                                                for c in self.currencies
                                            ):
                                                currency = Currency(
                                                    currency_code, buy_float, sell_float
                                                )
                                                self.currencies.append(currency)
                        except (ValueError, IndexError):
                            continue
