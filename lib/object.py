import logging
import time
from datetime import datetime
from typing import Any, Dict, Iterable, Optional
from urllib.parse import urlparse

import requests


MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = 15
ALLOWED_SCHEMES = {"https"}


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
        self.start_time = datetime.now()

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


def validate_fetch_url(url: str, allowed_hosts: Iterable[str]) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    allowed = {item.lower() for item in allowed_hosts}

    if parsed.scheme not in ALLOWED_SCHEMES:
        raise UnsafeURLError(f"Only HTTPS URLs are allowed: {url}")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with credentials are not allowed")
    if host not in allowed:
        raise UnsafeURLError(f"Host is not on the allowlist: {host}")
    if parsed.port not in (None, 443):
        raise UnsafeURLError(f"Only port 443 is allowed: {url}")
    return url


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
        self.timeout = timeout
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self.session = requests.Session()
        self.retry_config = RetryConfig()
        self.stats = RequestStats()
        self._setup_session()
        validate_fetch_url(self.url, self.allowed_hosts)

    def _setup_session(self) -> None:
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "text/html,application/xhtml+xml,application/xml,application/json,text/csv;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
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
        return self._make_request_with_retry(target_url, method, **kwargs).text

    def fetch_json(
        self, url: Optional[str] = None, method: str = "GET", **kwargs
    ) -> Dict[Any, Any]:
        target_url = url or self.url
        response = self._make_request_with_retry(target_url, method, **kwargs)
        return response.json()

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
                response.close()
                if not location:
                    raise requests.HTTPError("Redirect without Location header")
                next_url = requests.compat.urljoin(current, location)
                current = validate_fetch_url(next_url, self.allowed_hosts)
                method = "GET"
                kwargs.pop("data", None)
                kwargs.pop("json", None)
                continue

            content = b""
            for chunk in response.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                content += chunk
                if len(content) > MAX_RESPONSE_BYTES:
                    response.close()
                    raise requests.HTTPError("Response exceeded size limit")
            response._content = content
            return response

        raise requests.HTTPError("Too many redirects")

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
                raise requests.HTTPError(
                    f"HTTP {response.status_code}: {response.reason}"
                )

            except UnsafeURLError:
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
        raise last_exception

    def get_stats(self) -> Dict[str, Any]:
        duration = (datetime.now() - self.stats.start_time).total_seconds()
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


def parse_rate(value: Any) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text or text in {"-", "--", "----"}:
        return None
    try:
        rate = float(text)
    except ValueError:
        cleaned = "".join(ch for ch in text if ch.isdigit() or ch == ".")
        if not cleaned:
            return None
        try:
            rate = float(cleaned)
        except ValueError:
            return None
    if rate <= 0:
        return None
    return rate


class Currency:
    name: str
    buy_rate: float
    sell_rate: float

    def __init__(self, name: str, buy_rate: float, sell_rate: float) -> None:
        code = str(name).strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError(f"Invalid currency code: {name}")

        if not isinstance(buy_rate, (int, float)) or not isinstance(
            sell_rate, (int, float)
        ):
            raise ValueError(
                f"Exchange rates must be numeric: {code} buy={buy_rate}, sell={sell_rate}"
            )

        if buy_rate <= 0 or sell_rate <= 0:
            raise ValueError(
                f"Exchange rates must be positive: {code} buy={buy_rate}, sell={sell_rate}"
            )

        if buy_rate > 10000 or sell_rate > 10000:
            raise ValueError(
                f"Exchange rates out of reasonable range: {code} buy={buy_rate}, sell={sell_rate}"
            )

        self.name = code
        self.buy_rate = float(buy_rate)
        self.sell_rate = float(sell_rate)

    @property
    def buy(self) -> float:
        return self.buy_rate

    @property
    def sell(self) -> float:
        return self.sell_rate

    @property
    def spread(self) -> float:
        return self.sell_rate - self.buy_rate

    @property
    def spread_percentage(self) -> float:
        if self.buy_rate == 0:
            return 0.0
        return (self.spread / self.buy_rate) * 100

    def __str__(self) -> str:
        return f"{self.name}: Buy {self.buy_rate:.4f}, Sell {self.sell_rate:.4f}"

    def __repr__(self) -> str:
        return f"Currency('{self.name}', {self.buy_rate}, {self.sell_rate})"
