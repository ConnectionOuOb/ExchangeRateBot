import re
import bs4
import requests
import json
import time
import logging
from lib.object import BankInfo, Currency


class SinopacBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "807",
        name: str = "永豐銀行",
        url: str = "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html",
    ) -> None:
        super().__init__(code, name, url)

        self.currencies: list[Currency] = []
        self.logger = logging.getLogger(__name__)
        self._parse_html()

    def _parse_html(self) -> None:
        methods = [
            self._fetch_rates_from_api,
            self._fetch_rates_from_api_alternative,
            self._parse_static_html,
        ]

        for method in methods:
            try:
                method()
                if self.currencies:
                    break
            except Exception as e:
                self.logger.warning(f"永豐銀行嘗試方法 {method.__name__} 失敗: {e}")
                continue

        if not self.currencies:
            self.logger.warning("永豐銀行無法取得即時匯率")

    def _fetch_rates_from_api(self) -> None:
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Cache-Control": "max-age=0",
            }

            session = requests.Session()
            session.headers.update(headers)

            main_response = session.get(self.url, timeout=10)
            time.sleep(1)

            api_urls = [
                "https://mma.sinopac.com/ws/share/rate/ws_exchange.ashx?exchangeType=REMIT&Cross=genREMITResult",
                "https://bank.sinopac.com/MMA8/bank/js/rate/exchangeRate.js",
                "https://bank.sinopac.com/MMA8/bank/rate/exchangeRate.aspx",
            ]

            for api_url in api_urls:
                try:
                    response = session.get(api_url, timeout=10)
                    if response.status_code == 200:
                        if self._parse_api_response(response.text):
                            return
                except Exception as e:
                    self.logger.debug(f"嘗試API {api_url} 失敗: {e}")
                    continue

        except Exception as e:
            self.logger.debug(f"永豐銀行API呼叫失敗: {e}")

    def _fetch_rates_from_api_alternative(self) -> None:
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": "https://bank.sinopac.com/",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
            }

            mma_urls = [
                "https://mma.sinopac.com/mma/bank/exchange/mma_exchange.aspx",
                "https://mma.sinopac.com/mma/bank/rate/rate_query.aspx",
            ]

            for url in mma_urls:
                try:
                    response = requests.get(url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        if self._parse_html_response(response.text):
                            return
                except Exception:
                    continue

        except Exception as e:
            self.logger.debug(f"永豐銀行替代API呼叫失敗: {e}")

    def _parse_api_response(self, response_text: str) -> bool:
        try:
            if "genREMITResult(" in response_text:
                json_text = response_text.split("genREMITResult(")[1].rsplit(")", 1)[0]
                data = json.loads(json_text)

                if data and len(data) > 0 and data[0].get("Header") == "SUCCESS":
                    sub_info = data[0].get("SubInfo", [])
                    return self._extract_rates_from_sub_info(sub_info)

            elif response_text.strip().startswith(
                "{"
            ) or response_text.strip().startswith("["):
                data = json.loads(response_text)
                return self._extract_rates_from_json(data)

            return False

        except Exception as e:
            self.logger.debug(f"解析API回應失敗: {e}")
            return False

    def _extract_rates_from_sub_info(self, sub_info: list) -> bool:
        found_any = False

        for item in sub_info:
            currency_text = item.get("DataValue1", "")
            buy_rate = item.get("DataValue2", "")
            sell_rate = item.get("DataValue3", "")

            currency_match = re.search(r"\(([A-Z]{3})\)", currency_text)
            if currency_match:
                currency_code = currency_match.group(1)

                try:
                    if buy_rate and sell_rate and buy_rate != "-" and sell_rate != "-":
                        buy_float = float(buy_rate)
                        sell_float = float(sell_rate)

                        if buy_float > 0 and sell_float > 0:
                            currency = Currency(currency_code, buy_float, sell_float)
                            self.currencies.append(currency)
                            found_any = True
                except ValueError:
                    continue

        return found_any

    def _extract_rates_from_json(self, data) -> bool:
        found_any = False

        if isinstance(data, dict):
            for key, value in data.items():
                if "rate" in key.lower() or "exchange" in key.lower():
                    if isinstance(value, list):
                        for item in value:
                            if isinstance(item, dict):
                                found_any |= self._extract_rate_from_dict(item)
                    elif isinstance(value, dict):
                        found_any |= self._extract_rate_from_dict(value)
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    found_any |= self._extract_rate_from_dict(item)

        return found_any

    def _extract_rate_from_dict(self, item: dict) -> bool:
        try:
            currency_code = None
            for key in ["currency", "code", "symbol", "name"]:
                if key in item:
                    value = item[key]
                    if isinstance(value, str) and len(value) == 3:
                        currency_code = value.upper()
                        break

            if not currency_code:
                return False

            buy_rate = None
            sell_rate = None
            for key in ["buy", "buyRate", "buy_rate", "Cash_Buy", "Spot_Buy"]:
                if key in item:
                    buy_rate = item[key]
                    break

            for key in ["sell", "sellRate", "sell_rate", "Cash_Sell", "Spot_Sell"]:
                if key in item:
                    sell_rate = item[key]
                    break

            if buy_rate is not None and sell_rate is not None:
                buy_float = float(buy_rate)
                sell_float = float(sell_rate)

                if buy_float > 0 and sell_float > 0:
                    currency = Currency(currency_code, buy_float, sell_float)
                    self.currencies.append(currency)
                    return True

        except (ValueError, KeyError):
            pass

        return False

    def _parse_html_response(self, html_content: str) -> bool:
        try:
            soup = bs4.BeautifulSoup(html_content, "html.parser")
            return self._extract_from_html_table(soup)
        except Exception as e:
            self.logger.debug(f"解析HTML回應失敗: {e}")
            return False

    def _extract_from_html_table(self, soup: bs4.BeautifulSoup) -> bool:
        found_any = False

        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows[1:]:
                cols = row.find_all(["td", "th"])
                if len(cols) >= 3:
                    try:
                        currency_text = cols[0].get_text(strip=True)
                        buy_text = cols[1].get_text(strip=True)
                        sell_text = cols[2].get_text(strip=True)

                        currency_match = re.search(r"([A-Z]{3})", currency_text)
                        if currency_match:
                            currency_code = currency_match.group(1)

                            buy_match = re.search(r"([\d.]+)", buy_text)
                            sell_match = re.search(r"([\d.]+)", sell_text)

                            if buy_match and sell_match:
                                buy_rate = float(buy_match.group(1))
                                sell_rate = float(sell_match.group(1))

                                if buy_rate > 0 and sell_rate > 0:
                                    currency = Currency(
                                        currency_code, buy_rate, sell_rate
                                    )
                                    self.currencies.append(currency)
                                    found_any = True

                    except (ValueError, IndexError):
                        continue

        return found_any

    def _parse_static_html(self) -> None:
        try:
            content = self.fetch_url()
            soup = bs4.BeautifulSoup(content, "html.parser")

            scripts = soup.find_all("script")
            for script in scripts:
                if script.string:
                    self._extract_from_script(script.string)

            if not self.currencies:
                self._extract_from_html_table(soup)

        except Exception as e:
            self.logger.debug(f"靜態HTML解析失敗: {e}")

    def _extract_from_script(self, script_content: str) -> None:
        currency_patterns = {
            "USD": r"USD.*?([0-9.]+).*?([0-9.]+)",
            "EUR": r"EUR.*?([0-9.]+).*?([0-9.]+)",
            "JPY": r"JPY.*?([0-9.]+).*?([0-9.]+)",
            "GBP": r"GBP.*?([0-9.]+).*?([0-9.]+)",
            "AUD": r"AUD.*?([0-9.]+).*?([0-9.]+)",
            "CAD": r"CAD.*?([0-9.]+).*?([0-9.]+)",
            "CHF": r"CHF.*?([0-9.]+).*?([0-9.]+)",
            "HKD": r"HKD.*?([0-9.]+).*?([0-9.]+)",
            "SGD": r"SGD.*?([0-9.]+).*?([0-9.]+)",
            "CNY": r"CNY.*?([0-9.]+).*?([0-9.]+)",
        }

        for currency_code, pattern in currency_patterns.items():
            match = re.search(pattern, script_content)
            if match:
                try:
                    buy_rate = float(match.group(1))
                    sell_rate = float(match.group(2))

                    if buy_rate > 0 and sell_rate > 0:
                        currency = Currency(currency_code, buy_rate, sell_rate)
                        self.currencies.append(currency)
                except ValueError:
                    continue
