import json
import re
from typing import List, Optional, Dict, Any
from lib.object import BankInfo, Currency


class CathayBank(BankInfo):

    def __init__(
        self,
        code: str = "827",
        name: str = "Cathay United Bank",
        url: str = "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/",
    ) -> None:
        super().__init__(code, name, url)
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        methods = [
            self._method_html_parsing,
            self._method_fallback_scraping,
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

    def _method_html_parsing(self) -> Optional[List[Currency]]:
        try:
            from bs4 import BeautifulSoup

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-TW,zh;q=0.9",
            }

            content = self.fetch_url(headers=headers)
            soup = BeautifulSoup(content, "html.parser")

            currencies = []

            # 查找匯率表格
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all(["td", "th"])
                    if len(cells) >= 3:
                        try:
                            # 第一列：項目 Item，第二列：銀行買進，第三列：銀行賣出
                            item_text = cells[0].get_text(strip=True)
                            buy_text = cells[1].get_text(strip=True)
                            sell_text = cells[2].get_text(strip=True)

                            # 只處理即期匯率
                            if "即期匯率" in item_text:
                                continue

                            # 查找貨幣代碼
                            currency_match = re.search(r"([A-Z]{3})", item_text)
                            if not currency_match:
                                continue

                            currency_code = currency_match.group(1)

                            # 解析匯率數字
                            buy_rate = self._parse_rate(buy_text)
                            sell_rate = self._parse_rate(sell_text)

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

            # 如果從表格沒找到，嘗試從網頁中查找特定的匯率區塊
            if not currencies:
                currency_sections = soup.find_all(
                    "div", class_=re.compile(r".*currency.*|.*exchange.*")
                )
                for section in currency_sections:
                    text = section.get_text()
                    # 查找匯率模式，例如：美元USD 29.1800 29.2800
                    rate_matches = re.finditer(
                        r"([A-Z]{3})\s*(\d+\.\d+)\s*(\d+\.\d+)", text
                    )
                    for match in rate_matches:
                        currency_code = match.group(1)
                        buy_rate = float(match.group(2))
                        sell_rate = float(match.group(3))

                        if buy_rate > 0 and sell_rate > 0:
                            currencies.append(
                                Currency(currency_code, buy_rate, sell_rate)
                            )

            return currencies if currencies else None

        except ImportError:
            self.logger.error("需要安裝 beautifulsoup4: pip install beautifulsoup4")
            return None
        except Exception as e:
            return None

    def _parse_rate(self, rate_text: str) -> Optional[float]:
        """解析匯率文字為浮點數"""
        try:
            # 移除所有非數字和小數點的字符
            cleaned = re.sub(r"[^\d.]", "", rate_text.replace(",", ""))
            if cleaned and cleaned != "--":
                return float(cleaned)
        except (ValueError, AttributeError):
            pass
        return None

    def _method_fallback_scraping(self) -> Optional[List[Currency]]:
        """備用抓取方法"""
        try:
            from bs4 import BeautifulSoup

            # 嘗試其他可能的URL
            fallback_urls = [
                "https://www.cathaybk.com.tw/cathaybk/personal/deposit/currency-exchange-rate/",
                "https://www.cathaybk.com.tw/exchange-rate",
            ]

            for url in fallback_urls:
                try:
                    content = self.fetch_url(url=url)
                    soup = BeautifulSoup(content, "html.parser")

                    currencies = []
                    # 嘗試找到任何包含匯率數據的元素
                    text = soup.get_text()
                    rate_matches = re.finditer(
                        r"([A-Z]{3})\s*(\d+\.\d+)\s*(\d+\.\d+)", text
                    )
                    for match in rate_matches:
                        currency_code = match.group(1)
                        buy_rate = float(match.group(2))
                        sell_rate = float(match.group(3))

                        if buy_rate > 0 and sell_rate > 0:
                            currencies.append(
                                Currency(currency_code, buy_rate, sell_rate)
                            )

                    if currencies:
                        return currencies

                except Exception:
                    continue

            return None

        except ImportError:
            return None
