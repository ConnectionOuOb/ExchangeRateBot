import csv
import io


class DisplayManager:

    def __init__(self, args):
        self.args = args

    def display_results(self, banks):
        if self.args.quiet:
            return

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(["Bank", "Bank_Code", "Currency", "Buy_Rate", "Sell_Rate"])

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
                        ]
                    )
            else:
                writer.writerow([bank.name, bank.code, "N/A", "N/A", "N/A"])

        print(output.getvalue())

    def display_errors(self, errors):
        if errors and not self.args.quiet:
            output = io.StringIO()
            writer = csv.writer(output)

            writer.writerow(["Error_Type", "Error_Message"])
            for error in errors:
                writer.writerow(["ERROR", error])

            print(output.getvalue())

    def display_statistics(self, statistics):
        if self.args.quiet:
            return

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(["Statistic", "Value"])
        writer.writerow(["Total_Banks", statistics["total_banks"]])
        writer.writerow(["Successful_Banks", statistics["successful_banks"]])
        writer.writerow(["Total_Rates", statistics["total_rates"]])
        writer.writerow(["Currency_Types", len(statistics["currencies"])])

        if statistics["currencies"]:
            currencies_list = sorted(list(statistics["currencies"]))
            writer.writerow(["Currencies", ", ".join(currencies_list)])

        print(output.getvalue())

    def display_currency_comparison(self, all_currencies):
        if not all_currencies or self.args.quiet:
            return

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(
            [
                "Currency",
                "Bank",
                "Buy_Rate",
                "Sell_Rate",
                "Buy_Range_Min",
                "Buy_Range_Max",
                "Sell_Range_Min",
                "Sell_Range_Max",
                "Best_Buy_Bank",
                "Best_Sell_Bank",
            ]
        )

        for currency_code in sorted(all_currencies.keys()):
            currency_data = all_currencies[currency_code]

            if len(currency_data) > 1 or self.args.show_single:
                buy_rates = []
                sell_rates = []

                for data in currency_data:
                    buy_rates.append(data["buy"])
                    sell_rates.append(data["sell"])

                if len(currency_data) > 1 and buy_rates and sell_rates:
                    min_buy = min(buy_rates)
                    max_buy = max(buy_rates)
                    min_sell = min(sell_rates)
                    max_sell = max(sell_rates)

                    best_buy_bank = [
                        data for data in currency_data if data["buy"] == max_buy
                    ][0]["bank"]
                    best_sell_bank = [
                        data for data in currency_data if data["sell"] == min_sell
                    ][0]["bank"]

                    for data in currency_data:
                        writer.writerow(
                            [
                                currency_code,
                                data["bank"],
                                data["buy"],
                                data["sell"],
                                min_buy,
                                max_buy,
                                min_sell,
                                max_sell,
                                best_buy_bank,
                                best_sell_bank,
                            ]
                        )
                else:
                    for data in currency_data:
                        writer.writerow(
                            [
                                currency_code,
                                data["bank"],
                                data["buy"],
                                data["sell"],
                                "",
                                "",
                                "",
                                "",
                                "",
                                "",
                            ]
                        )

        print(output.getvalue())
