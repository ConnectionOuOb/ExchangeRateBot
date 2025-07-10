import requests
import time
import logging
from typing import Optional, Dict, Any
from datetime import datetime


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


class BankInfo:
    code: str
    name: str
    url: str

    def __init__(self, code: int, name: str, url: str) -> None:
        self.code = code
        self.name = name
        self.url = url
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self.session = requests.Session()
        self.retry_config = RetryConfig()
        self.stats = RequestStats()
        self._setup_session()

    def _setup_session(self) -> None:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        self.session.headers.update(headers)

        adapter = requests.adapters.HTTPAdapter(
            pool_connections=10, pool_maxsize=20, max_retries=0
        )
        self.session.mount("http://", adapter)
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

    def _make_request_with_retry(
        self, url: str, method: str = "GET", **kwargs
    ) -> requests.Response:
        last_exception = None

        for attempt in range(self.retry_config.max_attempts):
            try:
                start_time = time.time()
                self.stats.total_requests += 1

                if "timeout" not in kwargs:
                    kwargs["timeout"] = 15

                if attempt > 0:
                    self.logger.debug(
                        f"Retry {attempt}/{self.retry_config.max_attempts - 1}: {method} {url}"
                    )

                response = self.session.request(method, url, **kwargs)

                response_time = time.time() - start_time
                self.stats.total_response_time += response_time

                if response.status_code == 200:
                    self.stats.successful_requests += 1
                    return response
                else:
                    raise requests.HTTPError(
                        f"HTTP {response.status_code}: {response.reason}"
                    )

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

        self.logger.warning(f"{self.name} unable to retrieve exchange rate data")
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


class Currency:
    name: str
    buy_rate: float
    sell_rate: float

    def __init__(self, name: str, buy_rate: float, sell_rate: float) -> None:
        self.name = name
        self.buy_rate = buy_rate
        self.sell_rate = sell_rate

        if not isinstance(buy_rate, (int, float)) or not isinstance(
            sell_rate, (int, float)
        ):
            raise ValueError(
                f"Exchange rates must be numeric: {name} buy={buy_rate}, sell={sell_rate}"
            )

        if buy_rate <= 0 or sell_rate <= 0:
            raise ValueError(
                f"Exchange rates must be positive: {name} buy={buy_rate}, sell={sell_rate}"
            )

        if buy_rate > 1000 or sell_rate > 1000:
            raise ValueError(
                f"Exchange rates out of reasonable range: {name} buy={buy_rate}, sell={sell_rate}"
            )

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
