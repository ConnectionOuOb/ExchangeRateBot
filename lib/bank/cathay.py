from lib.object import BankInfo


class CathayBank(BankInfo):
    def __init__(
        self,
        code: str = "827",
        name: str = "國泰世華",
        url: str = "https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/",
    ) -> None:
        super().__init__(code, name, url)
