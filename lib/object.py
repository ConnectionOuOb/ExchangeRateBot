import requests


class BankInfo:
    code: str
    name: str
    url: str

    def __init__(self, code: int, name: str, url: str) -> None:
        self.code = code
        self.name = name
        self.url = url

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"

    def fetch_url(self) -> str:
        response = requests.get(self.url)

        return response.text


class Currency:
    name: str
    buy: float
    sell: float

    def __init__(self, name: str, buy: float, sell: float) -> None:
        self.name = name
        self.buy = buy
        self.sell = sell

    def __str__(self) -> str:
        return f"{self.name} - Buy:{self.buy}, Sell:{self.sell}"
