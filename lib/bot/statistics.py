class StatisticsManager:
    def __init__(self):
        self.statistics = {
            "total_banks": 0,
            "successful_banks": 0,
            "total_rates": 0,
            "currency_count": 0,
            "available_currencies": [],
            "errors": [],
        }
        self.all_currencies_data = []

    def initialize_banks_count(self, count):
        self.statistics["total_banks"] = count

    def add_bank_data(self, bank, bank_name, bank_code):
        if hasattr(bank, "currencies") and bank.currencies:
            self.statistics["successful_banks"] += 1
            self.statistics["total_rates"] += len(bank.currencies)

            currencies_data = []
            for currency in bank.currencies:
                currencies_data.append(currency)
                if currency.name not in self.statistics["available_currencies"]:
                    self.statistics["available_currencies"].append(currency.name)

            self.all_currencies_data.append((bank_name, bank_code, currencies_data))
        else:
            error_msg = f"{bank_name} unable to retrieve exchange rate data"
            self.statistics["errors"].append(error_msg)

    def add_error(self, error_msg):
        self.statistics["errors"].append(error_msg)

    def filter_currencies(self, target_currencies):
        filtered_data = []
        for bank_name, bank_code, currencies in self.all_currencies_data:
            filtered_currencies = [
                currency for currency in currencies if currency.name in target_currencies
            ]
            if filtered_currencies:
                filtered_data.append((bank_name, bank_code, filtered_currencies))

        self.all_currencies_data = filtered_data
        self.statistics["available_currencies"] = [
            code
            for code in self.statistics["available_currencies"]
            if code in target_currencies
        ]
        self.statistics["successful_banks"] = len(filtered_data)

    def update_total_rates(self, banks):
        total_rates = 0
        successful = 0
        for bank in banks:
            if hasattr(bank, "currencies") and bank.currencies:
                total_rates += len(bank.currencies)
                successful += 1
        self.statistics["total_rates"] = total_rates
        self.statistics["successful_banks"] = successful
        self.statistics["currency_count"] = len(self.statistics["available_currencies"])

    def get_statistics(self):
        self.statistics["currency_count"] = len(self.statistics["available_currencies"])
        return self.statistics.copy()

    def get_all_currencies(self):
        return self.all_currencies_data.copy()
