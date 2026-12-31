import json
import re
from typing import List, Optional

from lib.object import BankInfo, Currency, parse_rate


REMIT_URL = (
    "https://mma.sinopac.com/ws/share/rate/ws_exchange.ashx"
    "?exchangeType=REMIT&Cross=genREMITResult"
)


class SinopacBank(BankInfo):
    def __init__(
        self,
        code: str = "807",
        name: str = "SinoPac Bank",
        url: str = "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html",
        timeout: float = 15.0,
    ) -> None:
        super().__init__(
            code,
            name,
            url,
            allowed_hosts={"bank.sinopac.com", "mma.sinopac.com"},
            timeout=timeout,
        )
        self.currencies: List[Currency] = []
        self._fetch_exchange_rates()

    def _fetch_exchange_rates(self) -> None:
        try:
            payload = self.fetch_url(
                REMIT_URL,
                headers={
                    "Referer": self.url,
                    "Accept": "application/javascript, application/json, text/javascript, */*;q=0.8",
                },
            )
            self.currencies = self.parse_jsonp(payload)
        except Exception as exc:
            self.logger.warning("%s unable to retrieve exchange rate data: %s", self.name, exc)
            self.currencies = []

    @staticmethod
    def parse_jsonp(payload: str) -> List[Currency]:
        match = re.search(r"genREMITResult\((.*)\)\s*;?\s*$", payload, re.DOTALL)
        if not match:
            return []
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            return []
        if not isinstance(data, list) or not data:
            return []

        rows = data[0].get("SubInfo") if isinstance(data[0], dict) else None
        if not isinstance(rows, list):
            return []

        currencies: List[Currency] = []
        seen = set()
        for item in rows:
            if not isinstance(item, dict):
                continue
            code = str(item.get("DataValue4") or "").upper()
            if not code:
                found = re.search(r"\(([A-Z]{3})\)", str(item.get("DataValue1") or ""))
                code = found.group(1) if found else ""
            buy = parse_rate(item.get("DataValue2"))
            sell = parse_rate(item.get("DataValue3"))
            if not code or not buy or not sell or code in seen:
                continue
            try:
                currencies.append(Currency(code, buy, sell))
                seen.add(code)
            except ValueError:
                continue
        return currencies
