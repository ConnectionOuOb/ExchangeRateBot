import csv
import logging
import os
from datetime import datetime
from pathlib import Path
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

        path = Path(filename)
        if path.parent and str(path.parent) not in {"", "."}:
            path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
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
                    if getattr(bank, "currencies", None):
                        for currency in sorted(bank.currencies, key=lambda item: item.name):
                            writer.writerow(
                                [
                                    bank.name,
                                    bank.code,
                                    currency.name,
                                    currency.buy_rate,
                                    currency.sell_rate,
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
                writer.writerow(["Currency_Types", statistics["currency_count"]])

                if statistics["available_currencies"]:
                    currencies_list = sorted(statistics["available_currencies"])
                    writer.writerow(["Currencies", ", ".join(currencies_list)])

                if statistics["errors"]:
                    writer.writerow([])
                    writer.writerow(["Error_Type", "Error_Message"])
                    for error in statistics["errors"]:
                        writer.writerow(["ERROR", error])

            self.logger.info("Results saved to file: %s", path)
            if not self.args.quiet:
                print(f"\nResults saved to file: {path}")
            return True

        except OSError as exc:
            error_msg = f"Failed to save file: {exc}"
            self.logger.error(error_msg)
            if not self.args.quiet:
                print(error_msg)
            return False
