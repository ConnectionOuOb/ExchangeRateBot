import re
import bs4
import requests
import json
import time
import logging
from lib.object import BankInfo, Currency


class CathayBank(BankInfo):
    currencies: list[Currency]

    def __init__(
        self,
        code: str = "827",
        name: str = "國泰世華",
        url: str = "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/",
    ) -> None:
        super().__init__(code, name, url)

        self.currencies: list[Currency] = []
        self.logger = logging.getLogger(__name__)
        self._parse_html()

    def _parse_html(self) -> None:
        """解析國泰世華銀行的匯率資料"""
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
                self.logger.warning(f"國泰世華嘗試方法 {method.__name__} 失敗: {e}")
                continue

        # 如果沒有取得任何資料，記錄警告
        if not self.currencies:
            self.logger.warning("國泰世華無法取得即時匯率")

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
                if self._parse_rate_display(soup):
                    return

                if self._parse_from_scripts(soup):
                    return

                if self._parse_ajax_data(soup, session):
                    return

        except Exception as e:
            self.logger.debug(f"國泰世華主頁面解析失敗: {e}")

    def _parse_rate_display(self, soup: bs4.BeautifulSoup) -> bool:
        """解析匯率顯示區域"""
        found_any = False

        # 查找國泰世華的匯率顯示區域
        rate_selectors = [
            ".cubre-m-rateTable",
            ".rate-table",
            ".currency-table",
            "[class*='rate']",
            "[class*='currency']",
        ]

        for selector in rate_selectors:
            rate_elements = soup.select(selector)

            for element in rate_elements:
                # 查找貨幣資訊
                currency_elements = element.find_all(text=re.compile(r"[A-Z]{3}"))

                for currency_element in currency_elements:
                    currency_text = currency_element.strip()

                    # 提取貨幣代碼
                    currency_match = re.search(r"\b([A-Z]{3})\b", currency_text)
                    if currency_match:
                        currency_code = currency_match.group(1)

                        # 查找相關的匯率資料
                        parent = currency_element.parent
                        if parent:
                            # 在父元素中查找匯率
                            rate_texts = parent.find_all(
                                text=re.compile(r"[0-9]+\.?[0-9]*")
                            )

                            rates = []
                            for rate_text in rate_texts:
                                try:
                                    rate = float(rate_text.strip())
                                    if rate > 0:
                                        rates.append(rate)
                                except ValueError:
                                    continue

                            if len(rates) >= 2:
                                # 假設第一個是買入，第二個是賣出
                                buy_rate = rates[0]
                                sell_rate = rates[1]

                                # 檢查是否已存在
                                if not any(
                                    c.name == currency_code for c in self.currencies
                                ):
                                    currency = Currency(
                                        currency_code, buy_rate, sell_rate
                                    )
                                    self.currencies.append(currency)
                                    found_any = True

        return found_any

    def _parse_from_scripts(self, soup: bs4.BeautifulSoup) -> bool:
        """從JavaScript中解析匯率資料"""
        found_any = False

        scripts = soup.find_all("script")

        for script in scripts:
            if script.string:
                script_content = script.string

                # 查找包含匯率資料的模式
                patterns = [
                    # 查找JSON格式的匯率資料
                    r'["\']([A-Z]{3})["\']?\s*[:=]\s*{[^}]*["\']buy["\']?\s*[:=]\s*([0-9.]+)[^}]*["\']sell["\']?\s*[:=]\s*([0-9.]+)',
                    # 查找陣列格式的匯率資料
                    r'["\']([A-Z]{3})["\']?\s*[:=]\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]',
                    # 查找物件格式的匯率資料
                    r"([A-Z]{3})\s*[:=]\s*{[^}]*rate[^}]*([0-9.]+)[^}]*([0-9.]+)",
                ]

                for pattern in patterns:
                    matches = re.findall(pattern, script_content, re.IGNORECASE)
                    for match in matches:
                        if len(match) >= 3:
                            try:
                                currency_code = match[0]
                                buy_rate = float(match[1])
                                sell_rate = float(match[2])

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
                r'["\']([^"\']*\.json[^"\']*)["\']',
                r'["\']([^"\']*api[^"\']*)["\']',
            ]

            page_content = str(soup)

            for pattern in ajax_patterns:
                matches = re.findall(pattern, page_content)
                for match in matches:
                    if isinstance(match, str) and (
                        "rate" in match.lower() or "currency" in match.lower()
                    ):
                        ajax_url = match

                        # 如果是相對路徑，轉換為絕對路徑
                        if ajax_url.startswith("/"):
                            ajax_url = "https://www.cathaybk.com.tw" + ajax_url
                        elif not ajax_url.startswith("http"):
                            ajax_url = "https://www.cathaybk.com.tw/" + ajax_url

                        try:
                            response = session.get(ajax_url, timeout=10)
                            if response.status_code == 200:
                                # 嘗試解析JSON
                                try:
                                    data = response.json()
                                    if self._parse_json_data(data):
                                        return True
                                except json.JSONDecodeError:
                                    # 如果不是JSON，嘗試解析HTML
                                    soup = bs4.BeautifulSoup(
                                        response.text, "html.parser"
                                    )
                                    if self._parse_rate_display(soup):
                                        return True
                        except Exception:
                            continue

            return False

        except Exception as e:
            self.logger.debug(f"國泰世華AJAX解析失敗: {e}")
            return False

    def _parse_json_data(self, data) -> bool:
        """解析JSON格式的匯率資料"""
        found_any = False

        if isinstance(data, dict):
            # 尋找匯率資料
            for key, value in data.items():
                if "rate" in key.lower() or "currency" in key.lower():
                    if isinstance(value, dict):
                        found_any |= self._extract_rates_from_dict(value)
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, dict):
                                found_any |= self._extract_rates_from_dict(item)
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    found_any |= self._extract_rates_from_dict(item)

        return found_any

    def _extract_rates_from_dict(self, data: dict) -> bool:
        """從字典中提取匯率資料"""
        found_any = False

        # 常見的欄位名稱
        currency_fields = ["currency", "code", "symbol", "name", "currencyCode"]
        buy_fields = ["buy", "buyRate", "bankBuy", "spotBuy", "cashBuy"]
        sell_fields = ["sell", "sellRate", "bankSell", "spotSell", "cashSell"]

        currency_code = None
        buy_rate = None
        sell_rate = None

        # 查找貨幣代碼
        for field in currency_fields:
            if field in data:
                value = data[field]
                if isinstance(value, str):
                    if len(value) == 3 and value.isalpha():
                        currency_code = value.upper()
                        break
                    else:
                        match = re.search(r"([A-Z]{3})", value)
                        if match:
                            currency_code = match.group(1)
                            break

        # 查找買入匯率
        for field in buy_fields:
            if field in data:
                try:
                    buy_rate = float(data[field])
                    break
                except (ValueError, TypeError):
                    continue

        # 查找賣出匯率
        for field in sell_fields:
            if field in data:
                try:
                    sell_rate = float(data[field])
                    break
                except (ValueError, TypeError):
                    continue

        if currency_code and buy_rate and sell_rate and buy_rate > 0 and sell_rate > 0:
            # 檢查是否已存在
            if not any(c.name == currency_code for c in self.currencies):
                currency = Currency(currency_code, buy_rate, sell_rate)
                self.currencies.append(currency)
                found_any = True

        return found_any

    def _try_api_endpoints(self) -> None:
        """嘗試不同的API端點"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": "https://www.cathaybk.com.tw/",
            }

            # 可能的API端點
            api_urls = [
                "https://www.cathaybk.com.tw/cathaybk/api/exchange/rates",
                "https://www.cathaybk.com.tw/api/rates/foreign",
                "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/api/rates",
                "https://www.cathaybk.com.tw/cathaybk/data/rates.json",
            ]

            for url in api_urls:
                try:
                    response = requests.get(url, headers=headers, timeout=10)
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            if self._parse_json_data(data):
                                return
                        except json.JSONDecodeError:
                            # 如果不是JSON，嘗試解析HTML
                            soup = bs4.BeautifulSoup(response.text, "html.parser")
                            if self._parse_rate_display(soup):
                                return
                except Exception:
                    continue

        except Exception as e:
            self.logger.debug(f"國泰世華API端點嘗試失敗: {e}")

    def _try_mobile_version(self) -> None:
        """嘗試從手機版獲取資料"""
        try:
            mobile_url = "https://m.cathaybk.com.tw/rate/foreign"

            headers = {
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }

            response = requests.get(mobile_url, headers=headers, timeout=10)

            if response.status_code == 200:
                soup = bs4.BeautifulSoup(response.text, "html.parser")
                self._parse_rate_display(soup)

        except Exception as e:
            self.logger.debug(f"國泰世華手機版嘗試失敗: {e}")
