import re
import bs4
import requests
import json
import time
import logging
from lib.object import BankInfo, Currency


class CtbcBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "822",
        name: str = "中國信託",
        url: str = "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.html",
    ) -> None:
        super().__init__(code, name, url)

        self.currencies: list[Currency] = []
        self.logger = logging.getLogger(__name__)
        self._parse_html()

    def _parse_html(self) -> None:
        """解析中信銀行的匯率資料"""
        methods = [
            self._try_main_page,
            self._try_api_endpoints,
            self._try_mobile_version,
        ]

        for method in methods:
            try:
                method()
                if self.currencies:
                    break
            except Exception as e:
                self.logger.warning(f"中信銀行嘗試方法 {method.__name__} 失敗: {e}")
                continue

        # 如果沒有取得任何資料，記錄警告
        if not self.currencies:
            self.logger.warning("中信銀行無法取得即時匯率")

    def _try_main_page(self) -> None:
        """嘗試從主頁面獲取匯率資料"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
            }

            session = requests.Session()
            session.headers.update(headers)

            response = session.get(self.url, timeout=15)

            if response.status_code == 200:
                soup = bs4.BeautifulSoup(response.text, "html.parser")

                # 嘗試不同的解析方法
                if self._parse_rate_table(soup):
                    return

                if self._parse_from_scripts(soup):
                    return

                if self._parse_ajax_data(soup, session):
                    return

        except Exception as e:
            self.logger.debug(f"中信銀行主頁面解析失敗: {e}")

    def _parse_rate_table(self, soup: bs4.BeautifulSoup) -> bool:
        """解析匯率表格"""
        found_any = False

        # 查找各種可能的表格
        table_selectors = [
            "table.rate-table",
            "table[class*='rate']",
            "table[class*='exchange']",
            "table[id*='rate']",
            "table[id*='exchange']",
            "table",
        ]

        for selector in table_selectors:
            tables = soup.select(selector)

            for table in tables:
                rows = table.find_all("tr")

                for row in rows:
                    cells = row.find_all(["td", "th"])

                    if len(cells) >= 3:
                        # 查找貨幣資訊
                        currency_text = ""
                        for cell in cells[:2]:  # 前兩個儲存格通常包含貨幣資訊
                            currency_text += cell.get_text(strip=True) + " "

                        # 提取貨幣代碼
                        currency_match = re.search(r"\b([A-Z]{3})\b", currency_text)
                        if currency_match:
                            currency_code = currency_match.group(1)

                            # 查找匯率資料
                            for i in range(len(cells) - 1):
                                try:
                                    buy_text = cells[i].get_text(strip=True)
                                    sell_text = cells[i + 1].get_text(strip=True)

                                    # 檢查是否為數字
                                    if self._is_valid_rate(
                                        buy_text
                                    ) and self._is_valid_rate(sell_text):
                                        buy_float = float(buy_text)
                                        sell_float = float(sell_text)

                                        if buy_float > 0 and sell_float > 0:
                                            # 確保買入價格低於賣出價格（通常情況）
                                            if (
                                                buy_float < sell_float
                                                or abs(buy_float - sell_float) < 0.1
                                            ):
                                                currency = Currency(
                                                    currency_code, buy_float, sell_float
                                                )
                                                self.currencies.append(currency)
                                                found_any = True
                                                break
                                except ValueError:
                                    continue

        return found_any

    def _is_valid_rate(self, text: str) -> bool:
        """檢查是否為有效的匯率數字"""
        if not text or text == "-" or text == "":
            return False

        # 移除可能的符號和空格
        clean_text = re.sub(r"[^\d.]", "", text)

        try:
            float(clean_text)
            return True
        except ValueError:
            return False

    def _parse_from_scripts(self, soup: bs4.BeautifulSoup) -> bool:
        """從JavaScript中解析匯率資料"""
        found_any = False

        scripts = soup.find_all("script")

        for script in scripts:
            if script.string:
                script_content = script.string

                # 查找包含匯率資料的模式
                patterns = [
                    r'["\'](USD|EUR|JPY|GBP|HKD|AUD|CAD|CHF|SGD|SEK|NOK|DKK|ZAR|THB|CNY|NZD)["\']?\s*[:=]\s*{[^}]*["\'](buy|buyRate)["\']?\s*[:=]\s*([0-9.]+)[^}]*["\'](sell|sellRate)["\']?\s*[:=]\s*([0-9.]+)',
                    r'([A-Z]{3})["\']?\s*[:=]\s*{[^}]*([0-9.]+)[^}]*([0-9.]+)',
                    r'["\']([A-Z]{3})["\']?\s*[:=]\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]',
                ]

                for pattern in patterns:
                    matches = re.findall(pattern, script_content)
                    for match in matches:
                        if len(match) >= 3:
                            try:
                                currency_code = match[0]
                                buy_rate = float(match[-2])  # 倒數第二個數字
                                sell_rate = float(match[-1])  # 最後一個數字

                                if buy_rate > 0 and sell_rate > 0:
                                    # 檢查是否已存在
                                    if not any(
                                        c.name == currency_code for c in self.currencies
                                    ):
                                        currency = Currency(
                                            currency_code, buy_rate, sell_rate
                                        )
                                        self.currencies.append(currency)
                                        found_any = True
                            except (ValueError, IndexError):
                                continue

        return found_any

    def _parse_ajax_data(
        self, soup: bs4.BeautifulSoup, session: requests.Session
    ) -> bool:
        """嘗試從AJAX端點獲取資料"""
        try:
            # 查找可能的AJAX端點
            ajax_patterns = [
                r'url\s*:\s*["\']([^"\']*rate[^"\']*)["\']',
                r'ajax\s*:\s*["\']([^"\']*)["\']',
                r'src\s*=\s*["\']([^"\']*rate[^"\']*\.json[^"\']*)["\']',
            ]

            ajax_urls = []
            for pattern in ajax_patterns:
                matches = re.findall(pattern, soup.prettify())
                for match in matches:
                    # 確保是完整的URL
                    if match.startswith("http"):
                        ajax_urls.append(match)
                    elif match.startswith("/"):
                        ajax_urls.append(f"https://www.ctbcbank.com{match}")
                    else:
                        ajax_urls.append(f"https://www.ctbcbank.com/{match}")

            # 嘗試一些常見的AJAX端點
            ajax_urls.extend(
                [
                    "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates_ajax.json",
                    "https://www.ctbcbank.com/api/rates/foreign",
                    "https://www.ctbcbank.com/twrbo/api/exchange/rates",
                ]
            )

            for url in ajax_urls:
                try:
                    response = session.get(url, timeout=10)
                    if response.status_code == 200:
                        # 嘗試解析JSON
                        if self._parse_json_data(response.json()):
                            return True
                except Exception:
                    continue

        except Exception as e:
            self.logger.debug(f"AJAX資料解析失敗: {e}")

        return False

    def _parse_json_data(self, data) -> bool:
        """解析JSON匯率資料"""
        found_any = False

        try:
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        found_any |= self._extract_rates_from_dict(item)
            elif isinstance(data, dict):
                found_any |= self._extract_rates_from_dict(data)
        except Exception as e:
            self.logger.debug(f"JSON資料解析失敗: {e}")

        return found_any

    def _extract_rates_from_dict(self, data: dict) -> bool:
        """從字典中提取匯率資料"""
        found_any = False

        try:
            # 查找貨幣和匯率資料
            currency_keys = ["currency", "code", "symbol", "name"]
            buy_keys = ["buy", "buyRate", "buying", "cash_buy", "spot_buy"]
            sell_keys = ["sell", "sellRate", "selling", "cash_sell", "spot_sell"]

            currency_code = None
            buy_rate = None
            sell_rate = None

            # 查找貨幣代碼
            for key in currency_keys:
                if key in data:
                    value = data[key]
                    if isinstance(value, str):
                        match = re.search(r"\b([A-Z]{3})\b", value)
                        if match:
                            currency_code = match.group(1)
                            break

            # 查找匯率
            for key in buy_keys:
                if key in data:
                    try:
                        buy_rate = float(data[key])
                        break
                    except (ValueError, TypeError):
                        continue

            for key in sell_keys:
                if key in data:
                    try:
                        sell_rate = float(data[key])
                        break
                    except (ValueError, TypeError):
                        continue

            if (
                currency_code
                and buy_rate
                and sell_rate
                and buy_rate > 0
                and sell_rate > 0
            ):
                currency = Currency(currency_code, buy_rate, sell_rate)
                self.currencies.append(currency)
                found_any = True

            # 遞歸查找巢狀資料
            for key, value in data.items():
                if isinstance(value, dict):
                    found_any |= self._extract_rates_from_dict(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict):
                            found_any |= self._extract_rates_from_dict(item)

        except Exception as e:
            self.logger.debug(f"從字典提取匯率失敗: {e}")

        return found_any

    def _try_api_endpoints(self) -> None:
        """嘗試各種API端點"""
        api_endpoints = [
            "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.json",
            "https://api.ctbcbank.com/rates/foreign",
            "https://www.ctbcbank.com/api/exchange/rates",
            "https://www.ctbcbank.com/twrbo/api/rates",
        ]

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://www.ctbcbank.com/",
        }

        for endpoint in api_endpoints:
            try:
                response = requests.get(endpoint, headers=headers, timeout=10)
                if response.status_code == 200:
                    # 嘗試解析為JSON
                    try:
                        data = response.json()
                        if self._parse_json_data(data):
                            return
                    except json.JSONDecodeError:
                        # 嘗試解析為HTML
                        soup = bs4.BeautifulSoup(response.text, "html.parser")
                        if self._parse_rate_table(soup):
                            return
            except Exception as e:
                self.logger.debug(f"API端點 {endpoint} 失敗: {e}")
                continue

    def _try_mobile_version(self) -> None:
        """嘗試手機版網站"""
        mobile_urls = [
            "https://m.ctbcbank.com/rate/foreign",
            "https://www.ctbcbank.com/mobile/rate/foreign",
        ]

        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

        for url in mobile_urls:
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    soup = bs4.BeautifulSoup(response.text, "html.parser")
                    if self._parse_rate_table(soup):
                        return
            except Exception as e:
                self.logger.debug(f"中信銀行手機版嘗試失敗: {e}")
