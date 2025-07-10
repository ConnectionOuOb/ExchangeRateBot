import argparse


def create_parser():
    parser = argparse.ArgumentParser(
        description="台灣銀行匯率查詢系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例用法:
  %(prog)s                                    # 查詢所有銀行的所有貨幣
  %(prog)s --banks taiwan sinopac            # 只查詢台灣銀行和永豐銀行
  %(prog)s --currencies USD EUR JPY          # 只查詢美元、歐元、日圓
  %(prog)s --output rates.txt               # 將結果保存到指定檔案
  %(prog)s --quiet --save                   # 安靜模式並自動保存
  %(prog)s --verbose --log-level DEBUG     # 詳細輸出和除錯模式
        """,
    )

    parser.add_argument(
        "--banks",
        "-b",
        nargs="+",
        choices=["taiwan", "sinopac", "cathay", "post", "ctbc"],
        help="選擇要查詢的銀行 (預設: 全部)",
    )

    parser.add_argument(
        "--currencies", "-c", nargs="+", help="選擇要查詢的貨幣代碼 (例如: USD EUR JPY)"
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--output", "-o", help="指定輸出檔案名稱")
    output_group.add_argument(
        "--save",
        "-s",
        action="store_true",
        help="自動保存結果到檔案 (使用時間戳記命名)",
    )

    parser.add_argument(
        "--quiet", "-q", action="store_true", help="安靜模式 (不顯示結果到螢幕)"
    )

    parser.add_argument("--verbose", "-v", action="store_true", help="詳細輸出模式")

    parser.add_argument(
        "--show-single", action="store_true", help="顯示只有單一銀行提供的貨幣"
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="設定日誌等級 (預設: INFO)",
    )

    parser.add_argument("--log-file", help="指定日誌檔案")

    return parser
