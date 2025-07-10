import logging
import csv
from datetime import datetime
from typing import Optional


class FileHandler:

    def __init__(self, args):
        self.args = args
        self.logger = logging.getLogger(__name__)

    def save_results_to_file(self, banks, statistics, filename: Optional[str] = None):
        if filename is None:
            if self.args.output:
                filename = self.args.output
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"exchange_rates_{timestamp}.csv"

        try:
            with open(filename, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)

                writer.writerow(
                    ["Query_Time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
                )

                if self.args.banks:
                    writer.writerow(["Query_Banks", ", ".join(self.args.banks)])
                if self.args.currencies:
                    writer.writerow(
                        ["Query_Currencies", ", ".join(self.args.currencies)]
                    )

                writer.writerow([])

                writer.writerow(
                    [
                        "Bank",
                        "Bank_Code",
                        "Currency",
                        "Buy_Rate",
                        "Sell_Rate",
                        "Data_Source",
                    ]
                )

                for bank in banks:
                    if bank.currencies:
                        for currency in sorted(bank.currencies, key=lambda x: x.name):
                            writer.writerow(
                                [
                                    bank.name,
                                    bank.code,
                                    currency.name,
                                    currency.buy,
                                    currency.sell,
                                    bank.url,
                                ]
                            )
                    else:
                        writer.writerow(
                            [bank.name, bank.code, "N/A", "N/A", "N/A", bank.url]
                        )

                writer.writerow([])

                writer.writerow(["Statistic", "Value"])
                writer.writerow(["Total_Banks", statistics["total_banks"]])
                writer.writerow(["Successful_Banks", statistics["successful_banks"]])
                writer.writerow(["Total_Rates", statistics["total_rates"]])
                writer.writerow(["Currency_Types", len(statistics["currencies"])])

                if statistics["currencies"]:
                    currencies_list = sorted(list(statistics["currencies"]))
                    writer.writerow(["Currencies", ", ".join(currencies_list)])

                if statistics["errors"]:
                    writer.writerow([])
                    writer.writerow(["Error_Type", "Error_Message"])
                    for error in statistics["errors"]:
                        writer.writerow(["ERROR", error])

            self.logger.info(f"結果已保存到檔案: {filename}")
            if not self.args.quiet:
                print(f"\n結果已保存到檔案: {filename}")

        except Exception as e:
            error_msg = f"保存檔案失敗: {e}"
            self.logger.error(error_msg)
            if not self.args.quiet:
                print(error_msg)
