import logging
import logging.handlers
import sys
import os
import traceback
from datetime import datetime
from typing import Optional


class CustomFormatter(logging.Formatter):

    COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[35m",
        "RESET": "\033[0m",
    }

    def __init__(self, use_colors=True, detailed=False):
        self.use_colors = use_colors and sys.stdout.isatty()
        self.detailed = detailed

        if detailed:
            fmt = "%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s"
        else:
            fmt = "%(asctime)s | %(levelname)s: %(message)s"

        super().__init__(fmt, datefmt="%Y-%m-%d %H:%M:%S")

    def format(self, record):
        original_format = self._style._fmt

        if self.use_colors:
            color = self.COLORS.get(record.levelname, self.COLORS["RESET"])
            reset = self.COLORS["RESET"]

            if self.detailed:
                colored_format = f"{color}%(asctime)s{reset} | {color}%(name)s{reset} | {color}%(levelname)s{reset} | %(funcName)s:%(lineno)d | %(message)s"
            else:
                colored_format = (
                    f"%(asctime)s | {color}%(levelname)s{reset}: %(message)s"
                )

            self._style._fmt = colored_format

        formatted = super().format(record)

        self._style._fmt = original_format

        return formatted


class ExchangeRateLogger:

    def __init__(self, name: str, args):
        self.logger = logging.getLogger(name)
        self.args = args
        self.setup_logger()

        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "retry_count": 0,
            "start_time": datetime.now(),
            "errors": [],
        }

    def setup_logger(self):
        self.logger.handlers.clear()

        log_level = getattr(logging, self.args.log_level.upper())
        self.logger.setLevel(log_level)

        if not self.args.quiet:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(log_level)
            console_formatter = CustomFormatter(
                use_colors=True, detailed=self.args.verbose
            )
            console_handler.setFormatter(console_formatter)
            self.logger.addHandler(console_handler)

        if self.args.log_file:
            self._setup_file_handler(log_level)

        if self.args.save and not self.args.log_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_filename = f"exchange_rate_log_{timestamp}.log"
            self._setup_file_handler(log_level, log_filename)

        if not self.logger.handlers:
            self.logger.addHandler(logging.NullHandler())

    def _setup_file_handler(self, log_level, filename: Optional[str] = None):
        log_file = filename or self.args.log_file

        try:
            log_dir = os.path.dirname(log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir)

            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setLevel(log_level)

            file_formatter = CustomFormatter(use_colors=False, detailed=True)
            file_handler.setFormatter(file_formatter)

            self.logger.addHandler(file_handler)
            self.logger.info(f"Log file configured: {log_file}")

        except Exception as e:
            self.logger.error(f"Unable to setup log file {log_file}: {e}")

    def log_request(self, url: str, method: str = "GET"):
        self.stats["total_requests"] += 1
        self.logger.debug(f"Sending request {method} {url}")

    def log_request_success(self, url: str, response_code: int, response_time: float):
        self.stats["successful_requests"] += 1
        self.logger.debug(
            f"Request successful {url} - Status: {response_code}, Response time: {response_time:.2f}s"
        )

    def log_request_failure(self, url: str, error: Exception, retry_count: int = 0):
        self.stats["failed_requests"] += 1
        self.stats["retry_count"] += retry_count

        error_info = {
            "url": url,
            "error": str(error),
            "type": type(error).__name__,
            "retry_count": retry_count,
            "timestamp": datetime.now().isoformat(),
        }
        self.stats["errors"].append(error_info)

        if retry_count > 0:
            self.logger.warning(
                f"Request failed {url} (retry {retry_count} times): {error}"
            )
        else:
            self.logger.error(f"Request failed {url}: {error}")

        if self.logger.isEnabledFor(logging.DEBUG):
            self.logger.debug(f"Error details:\n{traceback.format_exc()}")

    def log_bank_start(self, bank_name: str, bank_code: str):
        self.logger.info(f"Starting processing {bank_name} ({bank_code})")

    def log_bank_success(
        self, bank_name: str, currency_count: int, processing_time: float
    ):
        self.logger.info(
            f"✓ {bank_name} processing completed - Retrieved {currency_count} currencies (time: {processing_time:.2f}s)"
        )

    def log_bank_failure(
        self, bank_name: str, error: Exception, processing_time: float
    ):
        self.logger.error(
            f"✗ {bank_name} processing failed (time: {processing_time:.2f}s): {error}"
        )

    def log_currency_found(
        self, bank_name: str, currency: str, buy_rate: float, sell_rate: float
    ):
        self.logger.debug(
            f"  Found currency {bank_name} - {currency}: Buy {buy_rate:.4f}, Sell {sell_rate:.4f}"
        )

    def log_parsing_method(self, bank_name: str, method_name: str, success: bool):
        status = "success" if success else "failed"
        self.logger.debug(f"  {bank_name} using method {method_name}: {status}")

    def log_retry_attempt(self, bank_name: str, attempt: int, max_attempts: int):
        self.logger.warning(f"  {bank_name} retry {attempt}/{max_attempts}")

    def log_statistics(self):
        duration = (datetime.now() - self.stats["start_time"]).total_seconds()
        success_rate = (
            self.stats["successful_requests"] / self.stats["total_requests"] * 100
            if self.stats["total_requests"] > 0
            else 0
        )

        self.logger.info(f"=== Execution Statistics ===")
        self.logger.info(f"Total execution time: {duration:.2f} seconds")
        self.logger.info(f"Total requests: {self.stats['total_requests']}")
        self.logger.info(f"Successful requests: {self.stats['successful_requests']}")
        self.logger.info(f"Failed requests: {self.stats['failed_requests']}")
        self.logger.info(f"Retry count: {self.stats['retry_count']}")
        self.logger.info(f"Success rate: {success_rate:.1f}%")

        if self.stats["errors"]:
            self.logger.info(f"Error details:")
            for error in self.stats["errors"]:
                self.logger.info(
                    f"  {error['type']}: {error['error']} (retries: {error['retry_count']})"
                )

    def get_stats(self):
        return self.stats.copy()

    def get_logger(self):
        return self.logger


def setup_logging(args):
    enhanced_logger = ExchangeRateLogger("ExchangeRateBot", args)
    logger = enhanced_logger.get_logger()
    package_logger = logging.getLogger("lib")
    package_logger.handlers.clear()
    package_logger.setLevel(logger.level)
    package_logger.propagate = False
    for handler in logger.handlers:
        package_logger.addHandler(handler)
    if not package_logger.handlers:
        package_logger.addHandler(logging.NullHandler())
    return logger


def get_enhanced_logger(name: str, args):
    return ExchangeRateLogger(name, args)
