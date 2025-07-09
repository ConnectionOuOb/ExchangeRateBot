import bs4
from lib.object import BankInfo, Currency


class TaiwanBank(BankInfo):
    def __init__(
        self,
        code: str = "004",
        name: str = "台灣銀行",
        url: str = "https://rate.bot.com.tw/xrt?Lang=zh-TW",
    ) -> None:
        super().__init__(code, name, url)

    def parse_html(self, html: str) -> list[Currency]:
        soup = bs4.BeautifulSoup(html, "html.parser")
