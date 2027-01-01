from .bot import ExchangeRateBot
from .display import DisplayManager
from .file_handler import FileHandler
from .logger import setup_logging
from .parser import create_parser
from .statistics import StatisticsManager

__version__ = "1.2.0"
__author__ = "Connection Lee"

__all__ = [
    "ExchangeRateBot",
    "setup_logging",
    "create_parser",
    "DisplayManager",
    "StatisticsManager",
    "FileHandler",
]
