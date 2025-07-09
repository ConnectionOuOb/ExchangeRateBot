from lib.object import BankInfo


class CtbcBank(BankInfo):
    def __init__(
        self,
        code: str = "822",
        name: str = "中國信託",
        url: str = "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.html",
    ) -> None:
        super().__init__(code, name, url)
