import json
import re
from typing import List, Optional, Dict, Any
from lib.object import BankInfo, Currency


class CtbcBank(BankInfo):

    def __init__(
        self,
        code: str = "822",
        name: str = "CTBC Bank",
        url: str = "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.html",
    ) -> None:
        super().__init__(code, name, url)
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        methods = [
            self._method_html_extraction,
            self._method_ajax_requests,
            self._method_api_endpoints,
        ]

        for i, method in enumerate(methods, 1):
            try:
                currencies = method()
                if currencies:
                    self.currencies = currencies
                    self.logger.info(
                        f"{self.name}初始化成功，取得 {len(currencies)} 種貨幣"
                    )
                    return
            except Exception as e:
                continue

        self.logger.warning(f"{self.name} unable to retrieve exchange rate data")

    def _method_html_extraction(self) -> Optional[List[Currency]]:
        """從HTML頁面提取匯率數據"""
        try:
            from bs4 import BeautifulSoup

            # 設置標準瀏覽器headers來避免防護機制
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Cache-Control": "max-age=0",
                "Referer": "https://www.ctbcbank.com/",
            }

            content = self.fetch_url(headers=headers)
            soup = BeautifulSoup(content, "html.parser")

            currencies = []

            # 查找JavaScript中嵌入的匯率數據
            script_tags = soup.find_all("script")
            for script in script_tags:
                if script.string and (
                    "rate" in script.string.lower()
                    or "currency" in script.string.lower()
                    or "exchange" in script.string.lower()
                    or "匯率" in script.string
                ):
                    # 查找可能的JSON數據結構
                    json_patterns = [
                        r"exchangeRates?\s*[:=]\s*(\[.*?\]|\{.*?\})",
                        r"currencyData\s*[:=]\s*(\[.*?\]|\{.*?\})",
                        r"rateData\s*[:=]\s*(\[.*?\]|\{.*?\})",
                        r"(?:rate|currency|exchange)\s*[:=]\s*(\[.*?\]|\{.*?\})",
                    ]

                    for pattern in json_patterns:
                        matches = re.findall(
                            pattern, script.string, re.DOTALL | re.IGNORECASE
                        )
                        for match in matches:
                            try:
                                data = json.loads(match)
                                parsed_currencies = self._parse_embedded_data(data)
                                if parsed_currencies:
                                    currencies.extend(parsed_currencies)
                            except json.JSONDecodeError:
                                continue

            # 查找表格數據
            if not currencies:
                tables = soup.find_all("table")
                for table in tables:
                    table_currencies = self._parse_html_table(table)
                    if table_currencies:
                        currencies.extend(table_currencies)

            # 從頁面文字中提取匯率
            if not currencies:
                text = soup.get_text()
                currencies = self._extract_rates_from_text(text)

            return currencies if currencies else None

        except ImportError:
            self.logger.error("需要安裝 beautifulsoup4: pip install beautifulsoup4")
            return None
        except Exception as e:
            return None

    def _method_ajax_requests(self) -> Optional[List[Currency]]:
        """嘗試AJAX請求獲取匯率數據"""
        ajax_endpoints = [
            "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/ajax/getForeignRates",
            "https://www.ctbcbank.com/twrbo/ajax/exchangeRate",
            "https://www.ctbcbank.com/api/exchange-rate",
            "https://www.ctbcbank.com/service/exchange-rate",
        ]

        headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": self.url,
        }

        # 嘗試不同的請求數據格式
        request_data_variants = [
            {"action": "getForeignRates", "type": "spot"},
            {"method": "getExchangeRate", "currency": "all"},
            {"service": "exchangeRate", "format": "json"},
            {"cmd": "getRates", "category": "foreign"},
        ]

        for endpoint in ajax_endpoints:
            for data in request_data_variants:
                try:
                    # 嘗試POST請求
                    response_text = self.fetch_url(
                        url=endpoint, method="POST", headers=headers, data=data
                    )

                    parsed = self._parse_json_response(response_text)
                    if parsed:
                        return parsed

                    # 如果JSON解析失敗，嘗試HTML解析
                    parsed = self._parse_html_response(response_text)
                    if parsed:
                        return parsed

                except Exception:
                    continue

        return None

    def _method_api_endpoints(self) -> Optional[List[Currency]]:
        """嘗試各種API端點"""
        api_urls = [
            "https://www.ctbcbank.com/api/v1/exchange-rate",
            "https://api.ctbcbank.com/exchange-rate",
            "https://m.ctbcbank.com/api/rates",
            "https://www.ctbcbank.com/mobile/api/currency",
        ]

        headers = {
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/json",
        }

        for url in api_urls:
            try:
                # 嘗試GET請求
                response_text = self.fetch_url(url=url, headers=headers)
                parsed = self._parse_json_response(response_text)
                if parsed:
                    return parsed

                # 嘗試POST請求
                post_data = {"currency": "all", "type": "spot"}
                response_text = self.fetch_url(
                    url=url, method="POST", headers=headers, json=post_data
                )
                parsed = self._parse_json_response(response_text)
                if parsed:
                    return parsed

            except Exception:
                continue

        return None

    def _extract_rates_from_text(self, text: str) -> Optional[List[Currency]]:
        """從純文字中提取匯率數據"""
        currencies = []

        # 查找匯率模式
        rate_patterns = [
            r"([A-Z]{3})\s*[^\d]*(\d+\.\d+)[^\d]*(\d+\.\d+)",
            r"([A-Z]{3})\s+(\d+\.\d+)\s+(\d+\.\d+)",
            r"([A-Z]{3}).*?買入.*?(\d+\.\d+).*?賣出.*?(\d+\.\d+)",
            r"([A-Z]{3}).*?(\d+\.\d+).*?(\d+\.\d+)",
        ]

        for pattern in rate_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)

            for match in matches:
                try:
                    currency_code = match.group(1)
                    rate1 = float(match.group(2))
                    rate2 = float(match.group(3))

                    # 確保是合理的匯率範圍
                    if rate1 <= 0 or rate2 <= 0 or rate1 > 1000 or rate2 > 1000:
                        continue

                    # 通常買入匯率較低，賣出匯率較高
                    buy_rate = min(rate1, rate2)
                    sell_rate = max(rate1, rate2)

                    if buy_rate != sell_rate:
                        # 避免重複
                        existing = [c.name for c in currencies]
                        if currency_code not in existing:
                            currencies.append(
                                Currency(currency_code, buy_rate, sell_rate)
                            )

                except (ValueError, AttributeError):
                    continue

        return currencies if currencies else None

    def _parse_json_response(self, response_text: str) -> Optional[List[Currency]]:
        """解析JSON回應"""
        try:
            data = json.loads(response_text)

            if isinstance(data, dict):
                if "data" in data:
                    rates_data = data["data"]
                elif "result" in data:
                    rates_data = data["result"]
                elif "exchangeRates" in data:
                    rates_data = data["exchangeRates"]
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

            return currencies if currencies else None

        except json.JSONDecodeError:
            return None

    def _parse_html_response(self, html_content: str) -> Optional[List[Currency]]:
        """解析HTML回應"""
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

    def _parse_embedded_data(self, data: Any) -> Optional[List[Currency]]:
        """解析嵌入的數據"""
        currencies = []

        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    currency = self._parse_rate_item(item)
                    if currency:
                        currencies.append(currency)
        elif isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, dict):
                    currency = self._parse_rate_item(value, key)
                    if currency:
                        currencies.append(currency)

        return currencies if currencies else None

    def _parse_html_table(self, table) -> Optional[List[Currency]]:
        """解析HTML表格"""
        currencies = []

        try:
            rows = table.find_all("tr")
            if not rows:
                return None

            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 3:
                    try:
                        # 假設第一列是貨幣，第二列是買入，第三列是賣出
                        currency_text = cells[0].get_text(strip=True)
                        buy_text = cells[1].get_text(strip=True)
                        sell_text = cells[2].get_text(strip=True)

                        currency_match = re.search(r"([A-Z]{3})", currency_text)
                        if currency_match and buy_text != "-" and sell_text != "-":
                            currency_code = currency_match.group(1)

                            # 解析匯率數字
                            buy_rate = self._parse_rate_number(buy_text)
                            sell_rate = self._parse_rate_number(sell_text)

                            if (
                                buy_rate
                                and sell_rate
                                and buy_rate > 0
                                and sell_rate > 0
                            ):
                                currencies.append(
                                    Currency(currency_code, buy_rate, sell_rate)
                                )

                    except (ValueError, AttributeError, IndexError):
                        continue

            return currencies if currencies else None

        except Exception:
            return None

    def _parse_rate_number(self, rate_text: str) -> Optional[float]:
        """解析匯率數字"""
        try:
            cleaned = re.sub(r"[^\d.]", "", rate_text.replace(",", ""))
            if cleaned and cleaned != "--":
                return float(cleaned)
        except (ValueError, AttributeError):
            pass
        return None

    def _parse_rate_item(
        self, item: Dict[str, Any], currency_code: str = None
    ) -> Optional[Currency]:
        """解析匯率項目"""
        currency_keys = ["currency", "currencyCode", "code", "symbol"]
        buy_keys = ["buyRate", "buy", "spotBuy", "buyingRate"]
        sell_keys = ["sellRate", "sell", "spotSell", "sellingRate"]

        if currency_code is None:
            for key in currency_keys:
                if key in item:
                    currency_code = str(item[key]).upper()
                    break

        if not currency_code or len(currency_code) != 3:
            return None

        buy_rate = None
        sell_rate = None

        for key in buy_keys:
            if key in item:
                try:
                    buy_rate = float(item[key])
                    break
                except (ValueError, TypeError):
                    continue

        for key in sell_keys:
            if key in item:
                try:
                    sell_rate = float(item[key])
                    break
                except (ValueError, TypeError):
                    continue

        if buy_rate and sell_rate and buy_rate > 0 and sell_rate > 0:
            try:
                return Currency(currency_code, buy_rate, sell_rate)
            except ValueError:
                pass

        return None
