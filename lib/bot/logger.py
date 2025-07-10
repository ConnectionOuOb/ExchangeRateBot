"""
日誌管理模組

負責設定和管理整個應用程式的日誌記錄功能。
"""

import logging


def setup_logging(args):
    """設定日誌記錄"""
    # 設定日誌等級
    log_level = getattr(logging, args.log_level.upper())

    # 設定日誌格式
    if args.verbose:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    else:
        log_format = "%(levelname)s: %(message)s"

    # 設定根日誌記錄器
    logging.basicConfig(level=log_level, format=log_format, datefmt="%Y-%m-%d %H:%M:%S")

    # 如果指定了日誌檔案，添加檔案處理器
    if args.log_file:
        file_handler = logging.FileHandler(args.log_file, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(file_formatter)
        logging.getLogger().addHandler(file_handler)

    return logging.getLogger(__name__)
