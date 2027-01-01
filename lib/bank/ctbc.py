from typing import List

from lib.object import BankInfo, Currency


class CtbcBank(BankInfo):
    def __init__(
        self,
        code: str = "822",
        name: str = "CTBC Bank",
        url: str = "https://www.ctbcbank.com/twrbo/zh_tw/dep_index/dep_ratequery/dep_foreign_rates.html",
        timeout: float = 15.0,
    ) -> None:
        super().__init__(
            code,
            name,
            url,
            allowed_hosts={"www.ctbcbank.com"},
            timeout=timeout,
        )
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        try:
            response_text = self.fetch_url()
        except Exception as exc:
            self.logger.warning("%s page request failed: %s", self.name, exc)
            return

        if "USD" not in response_text and "美元" not in response_text:
            self.logger.warning(
                "%s did not return a public rate table; automated access may be blocked",
                self.name,
            )
            return

        self.logger.warning(
            "%s returned a page without a machine-readable public rate table",
            self.name,
        )
