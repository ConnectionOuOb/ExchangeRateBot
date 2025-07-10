import json
import re
from typing import List, Optional, Dict, Any
from lib.object import BankInfo, Currency


class SinopacBank(BankInfo):

    def __init__(
        self,
        code: str = "807",
        name: str = "SinoPac Bank",
        url: str = "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html",
    ) -> None:
        super().__init__(code, name, url)
        self.currencies: List[Currency] = []
        self.base_url = "https://bank.sinopac.com"
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        methods = [
            self._method_html_scraping,
            self._method_api_fallback,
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

    def _method_html_scraping(self) -> Optional[List[Currency]]:
        """直接從HTML頁面抓取匯率資料"""
        try:
            from bs4 import BeautifulSoup

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }

            content = self.fetch_url(headers=headers)
            soup = BeautifulSoup(content, "html.parser")

            currencies = []

            # 嘗試從JavaScript中提取匯率數據
            script_tags = soup.find_all("script")
            for script in script_tags:
                if script.string and (
                    "ETSL" in script.string
                    or "ExchangeRate" in script.string
                    or "匯率" in script.string
                ):
                    # 查找可能的JSON數據
                    json_matches = re.findall(
                        r"[\[\{][^{}\[\]]*(?:[A-Z]{3})[^{}\[\]]*[\]\}]",
                        script.string,
                        re.DOTALL,
                    )
                    for match in json_matches:
                        try:
                            # 嘗試修復並解析JSON
                            cleaned_match = self._clean_json_string(match)
                            data = json.loads(cleaned_match)
                            parsed = self._parse_json_data(data)
                            if parsed:
                                currencies.extend(parsed)
                        except (json.JSONDecodeError, ValueError):
                            continue

            # 查找表格數據
            if not currencies:
                tables = soup.find_all("table")
                for table in tables:
                    table_currencies = self._parse_table_data(table)
                    if table_currencies:
                        currencies.extend(table_currencies)

            # 如果還是沒有找到，嘗試從頁面文字中提取
            if not currencies:
                text = soup.get_text()
                currencies = self._extract_rates_from_text(text)

            return currencies if currencies else None

        except ImportError:
            self.logger.error("需要安裝 beautifulsoup4: pip install beautifulsoup4")
            return None
        except Exception as e:
            return None

    def _clean_json_string(self, json_str: str) -> str:
        """清理JavaScript中的JSON字符串"""
        # 移除JavaScript註解
        json_str = re.sub(r"//.*?$", "", json_str, flags=re.MULTILINE)
        json_str = re.sub(r"/\*.*?\*/", "", json_str, flags=re.DOTALL)

        # 移除尾隨逗號
        json_str = re.sub(r",\s*}", "}", json_str)
        json_str = re.sub(r",\s*]", "]", json_str)

        return json_str.strip()

    def _parse_json_data(self, data: Any) -> Optional[List[Currency]]:
        """解析JSON數據中的匯率"""
        currencies = []

        if isinstance(data, list):
            for item in data:
                currency = self._parse_rate_item_from_json(item)
                if currency:
                    currencies.append(currency)
        elif isinstance(data, dict):
            # 可能是單一匯率對象
            currency = self._parse_rate_item_from_json(data)
            if currency:
                currencies.append(currency)

        return currencies if currencies else None

    def _parse_rate_item_from_json(self, item: Any) -> Optional[Currency]:
        """從JSON項目中解析匯率"""
        if not isinstance(item, dict):
            return None

        # 常見的匯率欄位名稱
        currency_keys = ["currency", "currencyCode", "code", "CURRENCY", "Currency"]
        buy_keys = ["buyRate", "buy", "spotBuy", "BUY_RATE", "買入"]
        sell_keys = ["sellRate", "sell", "spotSell", "SELL_RATE", "賣出"]

        currency_code = None
        buy_rate = None
        sell_rate = None

        # 查找貨幣代碼
        for key in currency_keys:
            if key in item:
                currency_code = str(item[key]).upper()
                break

        # 查找買入匯率
        for key in buy_keys:
            if key in item:
                try:
                    buy_rate = float(item[key])
                    break
                except (ValueError, TypeError):
                    continue

        # 查找賣出匯率
        for key in sell_keys:
            if key in item:
                try:
                    sell_rate = float(item[key])
                    break
                except (ValueError, TypeError):
                    continue

        if currency_code and len(currency_code) == 3 and buy_rate and sell_rate:
            if buy_rate > 0 and sell_rate > 0:
                try:
                    return Currency(currency_code, buy_rate, sell_rate)
                except ValueError:
                    pass

        return None

    def _parse_table_data(self, table) -> Optional[List[Currency]]:
        """解析表格中的匯率數據"""
        currencies = []

        try:
            rows = table.find_all("tr")

            for row in rows:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 3:
                    try:
                        # 假設第一列是貨幣，第二列是買入，第三列是賣出
                        currency_text = cells[0].get_text(strip=True)
                        buy_text = cells[1].get_text(strip=True)
                        sell_text = cells[2].get_text(strip=True)

                        # 查找貨幣代碼
                        currency_match = re.search(r"([A-Z]{3})", currency_text)
                        if not currency_match:
                            continue

                        currency_code = currency_match.group(1)

                        # 解析匯率
                        buy_rate = self._parse_rate_text(buy_text)
                        sell_rate = self._parse_rate_text(sell_text)

                        if buy_rate and sell_rate and buy_rate > 0 and sell_rate > 0:
                            currencies.append(
                                Currency(currency_code, buy_rate, sell_rate)
                            )

                    except (ValueError, AttributeError, IndexError):
                        continue

        except Exception:
            pass

        return currencies if currencies else None

    def _parse_rate_text(self, rate_text: str) -> Optional[float]:
        """解析匯率文字"""
        try:
            # 移除所有非數字和小數點的字符
            cleaned = re.sub(r"[^\d.]", "", rate_text.replace(",", ""))
            if cleaned and cleaned != "--" and cleaned != "-":
                return float(cleaned)
        except (ValueError, AttributeError):
            pass
        return None

    def _extract_rates_from_text(self, text: str) -> Optional[List[Currency]]:
        """從純文字中提取匯率"""
        currencies = []

        # 查找匯率模式：貨幣代碼 + 兩個數字
        rate_pattern = r"([A-Z]{3})\s*[^\d]*(\d+\.\d+)[^\d]*(\d+\.\d+)"
        matches = re.finditer(rate_pattern, text)

        for match in matches:
            try:
                currency_code = match.group(1)
                rate1 = float(match.group(2))
                rate2 = float(match.group(3))

                # 通常買入匯率較低，賣出匯率較高
                buy_rate = min(rate1, rate2)
                sell_rate = max(rate1, rate2)

                if buy_rate > 0 and sell_rate > 0 and buy_rate != sell_rate:
                    currencies.append(Currency(currency_code, buy_rate, sell_rate))

            except (ValueError, AttributeError):
                continue

        return currencies if currencies else None

    def _method_api_fallback(self) -> Optional[List[Currency]]:
        """備用API方法"""
        # 嘗試其他可能的API端點
        api_urls = [
            "https://mma.sinopac.com/MobileService/EchangeRate/GetExchangeRate",
            "https://bank.sinopac.com/api/exchange-rate",
            "https://www.sinopac.com/SinoPacBankWeb/api/exchange-rate",
        ]

        for url in api_urls:
            try:
                headers = {
                    "Accept": "application/json",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                }

                # 嘗試GET請求
                response_text = self.fetch_url(url=url, headers=headers)
                parsed = self._parse_json_data(json.loads(response_text))
                if parsed:
                    return parsed

            except Exception:
                continue

        return None
