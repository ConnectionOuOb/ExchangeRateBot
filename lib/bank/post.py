import re
import json
import logging
from typing import List, Optional, Any
from lib.object import BankInfo, Currency


class PostBank(BankInfo):
    def __init__(
        self,
        code: str = "700",
        name: str = "Chunghwa Post",
        url: str = "https://freeipost.post.gov.tw/pstacce/query2.html",
    ) -> None:
        super().__init__(code, name, url)
        self.logger = logging.getLogger(__name__)
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        methods = [
            self._method_angular_api,
            self._method_html_extraction,
            self._method_text_extraction,
            self._method_form_submission,
            self._method_mobile_version,
        ]

        for method in methods:
            try:
                result = method()
                if result:
                    self.currencies = result
                    break
            except Exception as e:
                self.logger.debug(f"Method {method.__name__} failed: {e}")
                continue

    def _method_angular_api(self) -> Optional[List[Currency]]:
        api_urls = [
            "https://freeipost.post.gov.tw/api/exchange-rates",
            "https://freeipost.post.gov.tw/api/currency",
            "https://freeipost.post.gov.tw/pstacce/api/rates",
            "https://www.post.gov.tw/api/exchange",
            "https://api.post.gov.tw/exchange-rates",
        ]

        headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": self.url,
        }

        for url in api_urls:
            try:
                response_text = self.fetch_url(url=url, headers=headers)
                parsed = self._parse_json_response(response_text)
                if parsed:
                    return parsed

                parsed = self._parse_html_response(response_text)
                if parsed:
                    return parsed
            except Exception:
                continue

        return None

    def _method_html_extraction(self) -> Optional[List[Currency]]:
        try:
            content = self.fetch_url()
            return self._parse_html_response(content)
        except Exception as e:
            self.logger.debug(f"HTML extraction failed: {e}")
            return None

    def _method_text_extraction(self) -> Optional[List[Currency]]:
        try:
            content = self.fetch_url()
            return self._extract_rates_from_text(content)
        except Exception as e:
            self.logger.debug(f"Text extraction failed: {e}")
            return None

    def _method_ajax_endpoints(self) -> Optional[List[Currency]]:
        ajax_urls = [
            f"{self.url}/ajax/rates",
            f"{self.url}/data/exchange-rates",
            "https://freeipost.post.gov.tw/ajax/exchange-rates",
            "https://www.post.gov.tw/ajax/currency-data",
        ]

        headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": self.url,
        }

        for url in ajax_urls:
            try:
                response_text = self.fetch_url(url=url, headers=headers)
                parsed = self._parse_json_response(response_text)
                if parsed:
                    return parsed

                parsed = self._parse_html_response(response_text)
                if parsed:
                    return parsed
            except Exception:
                continue

        return None

    def _method_form_submission(self) -> Optional[List[Currency]]:
        try:
            from bs4 import BeautifulSoup

            main_content = self.fetch_url()
            soup = BeautifulSoup(main_content, "html.parser")

            form = soup.find("form")
            if form:
                action = form.get("action", "")
                if action:
                    if not action.startswith("http"):
                        base_url = "/".join(self.url.split("/")[:3])
                        action = base_url + "/" + action.lstrip("/")

                    form_data = {}
                    for input_elem in form.find_all("input"):
                        name = input_elem.get("name")
                        value = input_elem.get("value", "")
                        if name:
                            form_data[name] = value

                    form_data.update(
                        {
                            "submit": "Query",
                            "currency": "all",
                        }
                    )

                    headers = {
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Referer": self.url,
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    }

                    response_text = self.fetch_url(
                        url=action, method="POST", headers=headers, data=form_data
                    )

                    result_soup = BeautifulSoup(response_text, "html.parser")
                    return self._extract_from_result_page(result_soup)

            return None

        except ImportError:
            return None
        except Exception as e:
            self.logger.debug(f"Form submission failed: {e}")
            return None

    def _method_mobile_version(self) -> Optional[List[Currency]]:
        mobile_urls = [
            "https://m.post.gov.tw/currency",
            "https://www.post.gov.tw/m/currency",
        ]

        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

        for url in mobile_urls:
            try:
                content = self.fetch_url(url=url, headers=headers)
                currencies = self._parse_html_response(content)
                if currencies:
                    return currencies
            except Exception as e:
                self.logger.debug(f"Mobile URL {url} failed: {e}")
                continue

        return None

    def _parse_json_response(self, response_text: str) -> Optional[List[Currency]]:
        try:
            data = json.loads(response_text)

            if isinstance(data, dict):
                if "data" in data:
                    rates_data = data["data"]
                elif "result" in data:
                    rates_data = data["result"]
                elif "currencies" in data:
                    rates_data = data["currencies"]
                elif "rates" in data:
                    rates_data = data["rates"]
                else:
                    rates_data = data
            else:
                rates_data = data

            currencies = []

            if isinstance(rates_data, list):
                for item in rates_data:
                    if isinstance(item, dict):
                        currency = self._parse_rate_item(item)
                        if currency:
                            currencies.append(currency)
            elif isinstance(rates_data, dict):
                for key, value in rates_data.items():
                    if isinstance(value, dict):
                        currency = self._parse_rate_item(value, key)
                        if currency:
                            currencies.append(currency)
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, dict):
                                currency = self._parse_rate_item(item)
                                if currency:
                                    currencies.append(currency)

            return currencies if currencies else None

        except json.JSONDecodeError as e:
            self.logger.debug(f"JSON parsing failed: {e}")
            return None

    def _parse_html_response(self, html_content: str) -> Optional[List[Currency]]:
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html_content, "html.parser")
            currencies = []

            tables = soup.find_all("table")
            for table in tables:
                table_currencies = self._parse_html_table(table)
                if table_currencies:
                    currencies.extend(table_currencies)

            return currencies if currencies else None

        except ImportError:
            return None
        except Exception as e:
            self.logger.debug(f"HTML response parsing failed: {e}")
            return None

    def _parse_html_table(self, table) -> Optional[List[Currency]]:
        currencies = []

        try:
            rows = table.find_all("tr")
            if not rows:
                return None

            header_row = rows[0]
            headers = [
                th.get_text(strip=True) for th in header_row.find_all(["th", "td"])
            ]

            currency_col = -1
            buy_col = -1
            sell_col = -1

            for i, header in enumerate(headers):
                header_lower = header.lower()
                if any(
                    keyword in header_lower for keyword in ["currency", "code", "幣別"]
                ):
                    currency_col = i
                elif any(
                    keyword in header_lower for keyword in ["buy", "買入", "現金買入"]
                ):
                    buy_col = i
                elif any(
                    keyword in header_lower for keyword in ["sell", "賣出", "現金賣出"]
                ):
                    sell_col = i

            if currency_col == -1 or buy_col == -1 or sell_col == -1:
                return None

            for row in rows[1:]:
                cells = row.find_all(["td", "th"])
                if len(cells) <= max(currency_col, buy_col, sell_col):
                    continue

                currency_text = cells[currency_col].get_text(strip=True)
                buy_text = cells[buy_col].get_text(strip=True)
                sell_text = cells[sell_col].get_text(strip=True)

                currency_code = self._extract_currency_code(currency_text)
                if not currency_code:
                    continue

                try:
                    buy_rate = float(re.sub(r"[^\d.]", "", buy_text))
                    sell_rate = float(re.sub(r"[^\d.]", "", sell_text))

                    if buy_rate > 0 and sell_rate > 0:
                        currency = Currency(currency_code, buy_rate, sell_rate)
                        currencies.append(currency)

                except (ValueError, AttributeError):
                    continue

            return currencies if currencies else None

        except Exception as e:
            self.logger.debug(f"HTML table parsing failed: {e}")
            return None

    def _parse_rate_item(
        self, item: dict, currency_code: str = None
    ) -> Optional[Currency]:
        if currency_code is None:
            for key in ["currency", "code", "symbol", "name"]:
                if key in item:
                    currency_code = item[key]
                    break

        if not currency_code:
            return None

        currency_code = self._extract_currency_code(str(currency_code))
        if not currency_code:
            return None

        buy_rate = None
        sell_rate = None

        for buy_key in ["buy", "buying", "cash_buying", "buy_rate"]:
            if buy_key in item:
                try:
                    buy_rate = float(item[buy_key])
                    break
                except (ValueError, TypeError):
                    continue

        for sell_key in ["sell", "selling", "cash_selling", "sell_rate"]:
            if sell_key in item:
                try:
                    sell_rate = float(item[sell_key])
                    break
                except (ValueError, TypeError):
                    continue

        if buy_rate and sell_rate and buy_rate > 0 and sell_rate > 0:
            return Currency(currency_code, buy_rate, sell_rate)

        return None

    def _extract_currency_code(self, text: str) -> Optional[str]:
        if not text:
            return None

        text = text.strip().upper()

        currency_match = re.search(r"\b([A-Z]{3})\b", text)
        if currency_match:
            return currency_match.group(1)

        currency_mapping = {
            "美元": "USD",
            "歐元": "EUR",
            "日圓": "JPY",
            "英鎊": "GBP",
            "港幣": "HKD",
            "澳幣": "AUD",
            "加幣": "CAD",
            "瑞郎": "CHF",
            "新幣": "SGD",
            "紐幣": "NZD",
            "人民幣": "CNY",
            "泰銖": "THB",
            "美金": "USD",
            "日元": "JPY",
            "韓元": "KRW",
            "南非幣": "ZAR",
        }

        for chinese_name, code in currency_mapping.items():
            if chinese_name in text:
                return code

        return None

    def _extract_from_result_page(self, soup) -> Optional[List[Currency]]:
        currencies = []

        tables = soup.find_all("table")
        for table in tables:
            table_currencies = self._parse_html_table(table)
            if table_currencies:
                currencies.extend(table_currencies)

        if currencies:
            return currencies

        divs = soup.find_all(
            "div", class_=lambda x: x and ("rate" in x or "currency" in x)
        )
        for div in divs:
            text = div.get_text()
            text_currencies = self._extract_rates_from_text(text)
            if text_currencies:
                currencies.extend(text_currencies)

        return currencies if currencies else None

    def _extract_rates_from_text(self, text: str) -> Optional[List[Currency]]:
        currencies = []

        patterns = [
            r"([A-Z]{3})\s*[：:]\s*買入\s*([0-9.]+)\s*賣出\s*([0-9.]+)",
            r"([A-Z]{3})\s*([0-9.]+)\s*([0-9.]+)",
            r"([A-Z]{3}).*?([0-9.]+).*?([0-9.]+)",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if len(match) == 3:
                    currency_code, buy_str, sell_str = match
                    try:
                        buy_rate = float(buy_str)
                        sell_rate = float(sell_str)

                        if buy_rate > 0 and sell_rate > 0:
                            currency = Currency(currency_code, buy_rate, sell_rate)
                            currencies.append(currency)

                    except ValueError:
                        continue

        return currencies if currencies else None
