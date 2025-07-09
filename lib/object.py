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
