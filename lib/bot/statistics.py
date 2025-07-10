"""
統計資訊模組

負責收集、計算和管理銀行匯率查詢的統計資訊。
"""


class StatisticsManager:
    """統計管理器，負責收集和計算統計資料"""

    def __init__(self):
        self.statistics = {
            "total_banks": 0,
            "successful_banks": 0,
            "total_rates": 0,
            "currencies": set(),
            "errors": [],
        }
        self.all_currencies = {}

    def initialize_banks_count(self, count):
        """設定銀行總數"""
        self.statistics["total_banks"] = count

    def add_bank_data(self, bank, bank_name, bank_code):
        """添加銀行資料到統計中"""
        if bank.currencies:
            self.statistics["successful_banks"] += 1
            self.statistics["total_rates"] += len(bank.currencies)

            # 收集所有貨幣
            for currency in bank.currencies:
                self.statistics["currencies"].add(currency.name)

                if currency.name not in self.all_currencies:
                    self.all_currencies[currency.name] = []
                self.all_currencies[currency.name].append(
                    {
                        "bank": bank_name,
                        "code": bank_code,
                        "buy": currency.buy,
                        "sell": currency.sell,
                    }
                )
        else:
            error_msg = f"{bank_name}無法取得匯率資料"
            self.statistics["errors"].append(error_msg)

    def add_error(self, error_msg):
        """添加錯誤訊息"""
        self.statistics["errors"].append(error_msg)

    def filter_currencies(self, target_currencies):
        """根據目標貨幣過濾統計資料"""
        # 過濾統計資料
        filtered_currencies = {}
        for currency_code, data_list in self.all_currencies.items():
            if currency_code in target_currencies:
                filtered_currencies[currency_code] = data_list
        self.all_currencies = filtered_currencies

        # 更新統計
        self.statistics["currencies"] = (
            set(target_currencies) & self.statistics["currencies"]
        )

    def update_total_rates(self, banks):
        """更新總匯率筆數"""
        self.statistics["total_rates"] = sum(len(bank.currencies) for bank in banks)

    def get_statistics(self):
        """取得統計資料"""
        return self.statistics.copy()

    def get_all_currencies(self):
        """取得所有貨幣資料"""
        return self.all_currencies.copy()
