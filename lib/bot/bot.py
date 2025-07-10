import sys
import os
import logging
from typing import List

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from lib.bank.taiwan import TaiwanBank
from lib.bank.sinopac import SinopacBank
from lib.bank.cathay import CathayBank
from lib.bank.post import PostBank
from lib.bank.ctbc import CtbcBank

from .logger import setup_logging
from .display import DisplayManager
from .statistics import StatisticsManager
from .file_handler import FileHandler


class ExchangeRateBot:

    def __init__(self, args):
        self.args = args
        self.banks = []

        self.logger = setup_logging(args)

        self.statistics_manager = StatisticsManager()
        self.display_manager = DisplayManager(args)
        self.file_handler = FileHandler(args)

        self.bank_configs = {
            "taiwan": (TaiwanBank, "Bank of Taiwan", "004"),
            "sinopac": (SinopacBank, "SinoPac Bank", "807"),
            "cathay": (CathayBank, "Cathay United Bank", "827"),
            "post": (PostBank, "Chunghwa Post", "700"),
            "ctbc": (CtbcBank, "CTBC Bank", "822"),
        }

    def _get_selected_banks(self) -> List[tuple]:
        if self.args.banks:
            selected_banks = []
            for bank_key in self.args.banks:
                if bank_key in self.bank_configs:
                    selected_banks.append(self.bank_configs[bank_key])
                else:
                    self.logger.warning(f"Unknown bank code: {bank_key}")
            return selected_banks
        else:
            return list(self.bank_configs.values())

    def initialize_banks(self):
        self.logger.info("Initializing exchange rate query system...")

        selected_bank_configs = self._get_selected_banks()
        self.statistics_manager.initialize_banks_count(len(selected_bank_configs))

        for bank_class, bank_name, bank_code in selected_bank_configs:
            try:
                self.logger.info(f"Initializing {bank_name}...")
                bank = bank_class()

                self.banks.append(bank)

                self.statistics_manager.add_bank_data(bank, bank_name, bank_code)

                if bank.currencies:
                    self.logger.info(
                        f"{bank_name} initialized successfully, retrieved {len(bank.currencies)} currencies"
                    )
                else:
                    self.logger.warning(
                        f"{bank_name} unable to retrieve exchange rate data"
                    )

            except Exception as e:
                error_msg = f"{bank_name} initialization failed: {str(e)}"
                self.statistics_manager.add_error(error_msg)
                self.logger.error(error_msg)

    def _filter_currencies(self):
        if self.args.currencies:
            target_currencies = [c.upper() for c in self.args.currencies]

            for bank in self.banks:
                bank.currencies = [
                    c for c in bank.currencies if c.name in target_currencies
                ]

            self.statistics_manager.filter_currencies(target_currencies)

            self.statistics_manager.update_total_rates(self.banks)

    def run(self):
        try:
            self.initialize_banks()

            if self.args.currencies:
                self._filter_currencies()

            statistics = self.statistics_manager.get_statistics()
            all_currencies = self.statistics_manager.get_all_currencies()

            self.display_manager.display_results(self.banks)
            self.display_manager.display_errors(statistics["errors"])
            self.display_manager.display_statistics(statistics)
            self.display_manager.display_currency_comparison(all_currencies)

            if self.args.output or self.args.save:
                self.file_handler.save_results_to_file(self.banks, statistics)

            self.logger.info("Program execution completed")

        except KeyboardInterrupt:
            self.logger.info("Program interrupted by user")
            if not self.args.quiet:
                print("\nProgram interrupted by user")
        except Exception as e:
            self.logger.error(f"Program execution error: {e}")
            if not self.args.quiet:
                print(f"Program execution error: {e}")
