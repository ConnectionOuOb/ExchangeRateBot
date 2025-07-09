from lib.object import BankInfo


class TaiwanBank(BankInfo):
    def __init__(
        self,
        code: str = "004",
        name: str = "台灣銀行",
        url: str = "https://rate.bot.com.tw/xrt?Lang=zh-TW",
    ) -> None:
        super().__init__(code, name, url)
