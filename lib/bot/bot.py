from typing import List

from lib.bank.cathay import CathayBank
from lib.bank.ctbc import CtbcBank
from lib.bank.post import PostBank
from lib.bank.sinopac import SinopacBank
from lib.bank.taiwan import TaiwanBank
from lib.object import validate_timeout

from .display import DisplayManager
from .file_handler import FileHandler
from .logger import setup_logging
from .statistics import StatisticsManager


class ExchangeRateBot:
    def __init__(self, args):
        self.args = args
        self.banks = []

        self.logger = setup_logging(args)

        self.statistics_manager = StatisticsManager()
        self.display_manager = DisplayManager(args)
        self.file_handler = FileHandler(args)
        self.timeout = validate_timeout(getattr(args, "timeout", 15.0))

        self.bank_configs = {
            "taiwan": (TaiwanBank, "Bank of Taiwan", "004"),
            "sinopac": (SinopacBank, "SinoPac Bank", "807"),
            "cathay": (CathayBank, "Cathay United Bank", "013"),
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
                    self.logger.warning("Unknown bank code: %s", bank_key)
            return selected_banks
        return list(self.bank_configs.values())

    def initialize_banks(self):
        self.logger.info("Initializing exchange rate query system...")

        selected_bank_configs = self._get_selected_banks()
        self.statistics_manager.initialize_banks_count(len(selected_bank_configs))

        for bank_class, bank_name, bank_code in selected_bank_configs:
            try:
                self.logger.info("Initializing %s...", bank_name)
                bank = bank_class(timeout=self.timeout)
                self.banks.append(bank)
                self.statistics_manager.add_bank_data(bank, bank_name, bank_code)

                if bank.currencies:
                    self.logger.info(
                        "%s initialized successfully, retrieved %s currencies",
                        bank_name,
                        len(bank.currencies),
                    )
                else:
                    self.logger.warning("%s unable to retrieve exchange rate data", bank_name)

            except Exception as exc:
                error_msg = f"{bank_name} initialization failed: {exc}"
                self.statistics_manager.add_error(error_msg)
                self.logger.error(error_msg)

    def _filter_currencies(self):
        if self.args.currencies:
            target_currencies = [c.upper() for c in self.args.currencies]

            for bank in self.banks:
                bank.currencies = [
                    currency
                    for currency in bank.currencies
                    if currency.name in target_currencies
                ]

            self.statistics_manager.filter_currencies(target_currencies)
            self.statistics_manager.update_total_rates(self.banks)

    def run(self) -> int:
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

            save_ok = True
            if self.args.output or self.args.save:
                save_ok = self.file_handler.save_results_to_file(self.banks, statistics)

            self.logger.info("Program execution completed")

            if statistics["successful_banks"] == 0:
                return 1
            if not save_ok:
                return 1
            return 0

        except KeyboardInterrupt:
            self.logger.info("Program interrupted by user")
            if not self.args.quiet:
                print("\nProgram interrupted by user")
            return 130
        except Exception as exc:
            self.logger.error("Program execution error: %s", exc)
            if not self.args.quiet:
                print(f"Program execution error: {exc}")
            return 1
        finally:
            for bank in self.banks:
                close = getattr(bank, "close", None)
                if callable(close):
                    close()
