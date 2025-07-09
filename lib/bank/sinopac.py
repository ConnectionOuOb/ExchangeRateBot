from lib.object import BankInfo


class SinopacBank(BankInfo):
    def __init__(
        self,
        code: str = "807",
        name: str = "永豐銀行",
        url: str = "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html",
    ) -> None:
        super().__init__(code, name, url)
