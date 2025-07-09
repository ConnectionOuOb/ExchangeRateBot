from lib.object import BankInfo


class PostBank(BankInfo):
    def __init__(
        self,
        code: str = "700",
        name: str = "中華郵政",
        url: str = "https://freeipost.post.gov.tw/pstacce/query2.html",
    ) -> None:
        super().__init__(code, name, url)
