import logging
import re
import time
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Iterable, Optional
from urllib.parse import urlparse

import requests

from lib.clock import now_taipei

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = 15.0
MAX_TIMEOUT = 60.0
ALLOWED_SCHEMES = {"https"}
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
RATE_PATTERN = re.compile(r"^(?:\d+(?:\.\d*)?|\.\d+)$")
MAX_RATE = Decimal("10000")


def close_response(response: requests.Response) -> None:
    raw = getattr(response, "raw", None)
    if raw is None:
        response._content_consumed = True
        return
    response.close()


class RetryConfig:
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 10.0,
        backoff_factor: float = 2.0,
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor


class RequestStats:
    def __init__(self):
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_response_time = 0.0
        self.start_time = now_taipei()

    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100

    @property
    def average_response_time(self) -> float:
        if self.successful_requests == 0:
            return 0.0
        return self.total_response_time / self.successful_requests


class UnsafeURLError(ValueError):
    """Raised when a request target is outside the bank allowlist."""


class NonRetryableHTTPError(requests.HTTPError):
    """Raised for HTTP failures that should not be retried."""


def validate_timeout(timeout: float) -> float:
    try:
        value = float(timeout)
    except (TypeError, ValueError) as exc:
        raise ValueError("Timeout must be a number of seconds") from exc
    if value <= 0 or value > MAX_TIMEOUT:
        raise ValueError(f"Timeout must be greater than 0 and at most {MAX_TIMEOUT:g}")
    return value


def validate_fetch_url(url: str, allowed_hosts: Iterable[str]) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    allowed = {item.lower().rstrip(".") for item in allowed_hosts}

    if parsed.scheme not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Only HTTPS URLs are allowed: {url}")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with credentials are not allowed")
    if not host:
        raise UnsafeURLError(f"URL is missing a host: {url}")
    if host not in allowed:
        raise UnsafeURLError(f"Host is not on the allowlist: {host}")
    if parsed.port not in (None, 443):
        raise UnsafeURLError(f"Only port 443 is allowed: {url}")
    return url


def decode_response_body(response: requests.Response) -> str:
    raw = response.content or b""
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")

    candidates: list[str] = []
    content_type = response.headers.get("Content-Type", "")
    charset_match = re.search(r"charset=([^\s;]+)", content_type, re.IGNORECASE)
    if charset_match:
        candidates.append(charset_match.group(1).strip("\"'"))
    encoding = (response.encoding or "").strip()
    if encoding and encoding.lower() not in {"iso-8859-1", "latin-1", "ascii"}:
        candidates.append(encoding)
    apparent = getattr(response, "apparent_encoding", None)
    if apparent:
        candidates.append(apparent)
    candidates.extend(["utf-8", "utf-8-sig", "cp950"])

    seen: set[str] = set()
    for candidate in candidates:
        key = candidate.lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            return raw.decode(candidate)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def parse_rate(value: Any) -> Optional[Decimal]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        rate = value
    elif isinstance(value, int):
        rate = Decimal(value)
    elif isinstance(value, float):
        rate = Decimal(str(value))
    else:
        text = str(value).strip().replace(",", "").replace(" ", "")
        if not text or text in {"-", "--", "----", "N/A", "n/a"}:
            return None
        if not RATE_PATTERN.match(text):
            return None
        try:
            rate = Decimal(text)
        except InvalidOperation:
            return None
    if rate <= 0 or rate > MAX_RATE:
        return None
    return rate


def format_rate(value: Decimal | int | float | str) -> str:
    rate = value if isinstance(value, Decimal) else Decimal(str(value))
    text = format(rate, "f")
    if "." not in text:
        return f"{text}.0000"
    whole, fraction = text.split(".", 1)
    fraction = fraction.rstrip("0")
    if len(fraction) < 4:
        fraction = fraction.ljust(4, "0")
    return f"{whole}.{fraction}"


def csv_safe(value: Any) -> str:
    text = "" if value is None else str(value)
    if text[:1] in {"=", "+", "-", "@", "\t", "\r"}:
        return f"'{text}"
    return text


class BankInfo:
    code: str
    name: str
    url: str

    def __init__(
        self,
        code: str,
        name: str,
        url: str,
        allowed_hosts: Optional[Iterable[str]] = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.code = str(code)
        self.name = name
        self.url = url
        parsed = urlparse(url)
        default_hosts = {parsed.hostname.lower()} if parsed.hostname else set()
        self.allowed_hosts = {host.lower() for host in (allowed_hosts or default_hosts)}
        self.timeout = validate_timeout(timeout)
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self.session = requests.Session()
        self.retry_config = RetryConfig()
        self.stats = RequestStats()
        self._setup_session()
        validate_fetch_url(self.url, self.allowed_hosts)

    def close(self) -> None:
        self.session.close()

    def _setup_session(self) -> None:
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": (
                "text/html,application/xhtml+xml,application/xml,"
                "application/json,text/csv;q=0.9,*/*;q=0.8"
            ),
            "Accept-Language": "zh-TW,zh-Hant;q=0.9,en;q=0.8",
        }
        self.session.headers.update(headers)
        self.session.verify = True
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=4, pool_maxsize=8, max_retries=0
        )
        self.session.mount("https://", adapter)

    def fetch_url(
        self, url: Optional[str] = None, method: str = "GET", **kwargs
    ) -> str:
        target_url = url or self.url
        response = self._make_request_with_retry(target_url, method, **kwargs)
        try:
            return decode_response_body(response)
        finally:
            close_response(response)

    def fetch_json(
        self, url: Optional[str] = None, method: str = "GET", **kwargs
    ) -> Any:
        target_url = url or self.url
        response = self._make_request_with_retry(target_url, method, **kwargs)
        try:
            return response.json()
        finally:
            close_response(response)

    def _request_once(self, url: str, method: str, **kwargs) -> requests.Response:
        current = validate_fetch_url(url, self.allowed_hosts)
        kwargs.setdefault("timeout", self.timeout)
        kwargs["verify"] = True
        kwargs["allow_redirects"] = False
        kwargs["stream"] = True

        for _ in range(4):
            response = self.session.request(method, current, **kwargs)
            if response.is_redirect or response.is_permanent_redirect:
                location = response.headers.get("Location")
                close_response(response)
                if not location:
                    raise NonRetryableHTTPError("Redirect without Location header")
                next_url = requests.compat.urljoin(current, location)
                current = validate_fetch_url(next_url, self.allowed_hosts)
                method = "GET"
                kwargs.pop("data", None)
                kwargs.pop("json", None)
                continue

            content = b""
            try:
                for chunk in response.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    content += chunk
                    if len(content) > MAX_RESPONSE_BYTES:
                        raise NonRetryableHTTPError("Response exceeded size limit")
            finally:
                close_response(response)
            response._content = content
            return response

        raise NonRetryableHTTPError("Too many redirects")

    def _make_request_with_retry(
        self, url: str, method: str = "GET", **kwargs
    ) -> requests.Response:
        last_exception = None
        method = method.upper()
        if method not in {"GET", "POST"}:
            raise ValueError(f"Unsupported HTTP method: {method}")

        for attempt in range(self.retry_config.max_attempts):
            try:
                start_time = time.time()
                self.stats.total_requests += 1

                if attempt > 0:
                    self.logger.debug(
                        "Retry %s/%s: %s %s",
                        attempt,
                        self.retry_config.max_attempts - 1,
                        method,
                        url,
                    )

                response = self._request_once(url, method, **kwargs)
                response_time = time.time() - start_time
                self.stats.total_response_time += response_time

                if response.status_code == 200:
                    self.stats.successful_requests += 1
                    return response
                error = requests.HTTPError(
                    f"HTTP {response.status_code}: {response.reason}"
                )
                close_response(response)
                if response.status_code not in RETRYABLE_STATUS:
                    raise NonRetryableHTTPError(str(error)) from error
                raise error

            except (UnsafeURLError, NonRetryableHTTPError, ValueError):
                self.stats.failed_requests += 1
                raise
            except Exception as e:
                last_exception = e
                self.stats.failed_requests += 1

                if attempt < self.retry_config.max_attempts - 1:
                    delay = min(
                        self.retry_config.base_delay
                        * (self.retry_config.backoff_factor**attempt),
                        self.retry_config.max_delay,
                    )
                    time.sleep(delay)

        self.logger.warning("%s unable to retrieve exchange rate data", self.name)
        if last_exception is None:
            raise requests.HTTPError("Request failed without an exception")
        raise last_exception

    def get_stats(self) -> Dict[str, Any]:
        duration = (now_taipei() - self.stats.start_time).total_seconds()
        return {
            "bank_name": self.name,
            "bank_code": self.code,
            "total_requests": self.stats.total_requests,
            "successful_requests": self.stats.successful_requests,
            "failed_requests": self.stats.failed_requests,
            "success_rate": self.stats.success_rate,
            "average_response_time": self.stats.average_response_time,
            "total_duration": duration,
        }

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Currency:
    name: str
    buy_rate: Decimal
    sell_rate: Decimal

    def __init__(self, name: str, buy_rate: Any, sell_rate: Any) -> None:
        code = str(name).strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError(f"Invalid currency code: {name}")

        parsed_buy = parse_rate(buy_rate)
        parsed_sell = parse_rate(sell_rate)
        if parsed_buy is None or parsed_sell is None:
            raise ValueError(
                f"Exchange rates must be positive decimals: {code} buy={buy_rate}, sell={sell_rate}"
            )

        self.name = code
        self.buy_rate = parsed_buy
        self.sell_rate = parsed_sell

    @property
    def buy(self) -> Decimal:
        return self.buy_rate

    @property
    def sell(self) -> Decimal:
        return self.sell_rate

    @property
    def spread(self) -> Decimal:
        return self.sell_rate - self.buy_rate

    @property
    def spread_percentage(self) -> Decimal:
        if self.buy_rate == 0:
            return Decimal("0")
        return (self.spread / self.buy_rate) * Decimal("100")

    def __str__(self) -> str:
        return (
            f"{self.name}: Buy {format_rate(self.buy_rate)}, "
            f"Sell {format_rate(self.sell_rate)}"
        )

    def __repr__(self) -> str:
        return f"Currency('{self.name}', {self.buy_rate}, {self.sell_rate})"
