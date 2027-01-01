import json
import re
from typing import Any, List

from lib.object import BankInfo, Currency, parse_rate

JSON_URL = "https://mma.sinopac.com/ws/share/rate/ws_exchange.ashx"
REMIT_URL = f"{JSON_URL}?exchangeType=REMIT&Cross=genREMITResult"
PAGE_URL = "https://bank.sinopac.com/MMA8/bank/html/rate/bank_ExchangeRate.html"


class SinopacBank(BankInfo):
    def __init__(
        self,
        code: str = "807",
        name: str = "SinoPac Bank",
        url: str = PAGE_URL,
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
        headers = {
            "Referer": self.url,
            "Accept": "application/javascript, application/json, text/javascript, */*;q=0.8",
        }
        errors: list[str] = []
        try:
            payload = self.fetch_url(REMIT_URL, headers=headers)
            parsed = self.parse_payload(payload)
            if parsed:
                self.currencies = parsed
                return
            if self._looks_unavailable(payload):
                errors.append("public remittance feed returned an HTML notice")
            else:
                errors.append("JSONP remittance feed contained no usable quotes")
        except Exception as exc:
            errors.append(str(exc))

        try:
            payload = self.fetch_url(
                JSON_URL,
                method="POST",
                data={"exchangeType": "REMIT"},
                headers={
                    **headers,
                    "Accept": "application/json, text/javascript, */*;q=0.8",
                },
            )
            parsed = self.parse_payload(payload)
            if parsed:
                self.currencies = parsed
                return
            if self._looks_unavailable(payload):
                errors.append("public remittance POST returned an HTML notice")
            else:
                errors.append("JSON remittance feed contained no usable quotes")
        except Exception as exc:
            errors.append(str(exc))

        self.logger.warning(
            "%s unable to retrieve exchange rate data: %s",
            self.name,
            "; ".join(errors) or "no quotes",
        )
        self.currencies = []

    @staticmethod
    def _looks_unavailable(payload: str) -> bool:
        text = payload.lstrip().lower()
        return text.startswith("<!doctype html") or text.startswith("<html")

    @classmethod
    def parse_payload(cls, payload: str) -> List[Currency]:
        stripped = payload.strip()
        if not stripped or cls._looks_unavailable(stripped):
            return []
        jsonp = cls.parse_jsonp(stripped)
        if jsonp:
            return jsonp
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            return []
        return cls.parse_json(data)

    @classmethod
    def parse_jsonp(cls, payload: str) -> List[Currency]:
        match = re.search(
            r"genREMITResult\((.*)\)\s*;?\s*$", payload.strip(), re.DOTALL
        )
        if not match:
            return []
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            return []
        return cls.parse_json(data)

    @classmethod
    def parse_json(cls, data: Any) -> List[Currency]:
        if not isinstance(data, list) or not data:
            return []

        first = data[0]
        if not isinstance(first, dict):
            return []
        header = str(first.get("Header") or "")
        if header and header.upper() != "SUCCESS":
            return []
        rows = first.get("SubInfo")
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
            if not code or buy is None or sell is None or code in seen:
                continue
            try:
                currencies.append(Currency(code, buy, sell))
                seen.add(code)
            except ValueError:
                continue
        return currencies
