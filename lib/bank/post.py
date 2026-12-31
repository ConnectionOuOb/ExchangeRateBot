from typing import List

from lib.object import BankInfo, Currency


class PostBank(BankInfo):
    def __init__(
        self,
        code: str = "700",
        name: str = "Chunghwa Post",
        url: str = "https://freeipost.post.gov.tw/pstacce/query2.html",
        timeout: float = 15.0,
    ) -> None:
        super().__init__(
            code,
            name,
            url,
            allowed_hosts={"freeipost.post.gov.tw", "www.post.gov.tw"},
            timeout=timeout,
        )
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        try:
            html = self.fetch_url()
        except Exception as exc:
            self.logger.warning("%s page request failed: %s", self.name, exc)
            return

        # The official page is an Angular app. Rates are not present in static HTML.
        if "{{" in html or "ng-app" in html:
            self.logger.warning(
                "%s publishes rates through a JavaScript client; static HTML has no quotes",
                self.name,
            )
            return

        self.logger.warning("%s unable to retrieve exchange rate data", self.name)
