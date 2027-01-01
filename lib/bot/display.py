import re
import sys
from decimal import Decimal
from typing import List, Optional

from lib.clock import format_taipei
from lib.object import format_rate


class Colors:

    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    RESET = "\033[0m"

    BG_GREEN = "\033[102m"
    BG_RED = "\033[101m"
    BG_YELLOW = "\033[103m"

    @classmethod
    def is_supported(cls) -> bool:
        return sys.stdout.isatty()


class TableFormatter:

    def __init__(self, use_colors: bool = True):
        self.use_colors = use_colors and Colors.is_supported()

    def _strip_ansi(self, text: str) -> str:
        ansi_escape = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        return ansi_escape.sub("", text)

    def _get_display_width(self, text: str) -> int:
        return len(self._strip_ansi(str(text)))

    def format_table(
        self, headers: List[str], rows: List[List[str]], title: Optional[str] = None
    ) -> str:
        if not rows:
            return self._format_empty_table(title)

        col_widths = [self._get_display_width(header) for header in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = max(
                        col_widths[i], self._get_display_width(str(cell))
                    )

        output = []

        if title:
            output.append(
                self._format_title(title, sum(col_widths) + len(headers) * 3 - 1)
            )

        output.append(self._format_border(col_widths, "┌", "┬", "┐", "─"))

        header_row = self._format_row(headers, col_widths, bold=True)
        output.append(header_row)

        output.append(self._format_border(col_widths, "├", "┼", "┤", "─"))

        for i, row in enumerate(rows):
            formatted_row = self._format_row(row, col_widths)
            output.append(formatted_row)

        output.append(self._format_border(col_widths, "└", "┴", "┘", "─"))

        return "\n".join(output)

    def _format_title(self, title: str, width: int) -> str:
        if self.use_colors:
            title = f"{Colors.BOLD}{Colors.BLUE}{title}{Colors.RESET}"

        title_display_width = self._get_display_width(title)
        padding = max(0, width - title_display_width)
        left_pad = padding // 2
        right_pad = padding - left_pad

        return f"{'─' * left_pad} {title} {'─' * right_pad}"

    def _format_empty_table(self, title: Optional[str]) -> str:
        if title:
            return f"\n{self._format_title(title, 50)}\n┌──────────────────────────────────────────────────┐\n│                   No Data Available                   │\n└──────────────────────────────────────────────────┘\n"
        return "No Data Available"

    def _format_border(
        self, col_widths: List[int], left: str, mid: str, right: str, fill: str
    ) -> str:
        segments = [fill * (width + 2) for width in col_widths]
        return left + mid.join(segments) + right

    def _format_row(
        self, cells: List[str], col_widths: List[int], bold: bool = False
    ) -> str:
        formatted_cells = []
        for i, cell in enumerate(cells):
            if i < len(col_widths):
                cell_str = str(cell)
                display_width = self._get_display_width(cell_str)
                padding_needed = col_widths[i] - display_width
                padded = f" {cell_str}{' ' * padding_needed} "

                if bold and self.use_colors:
                    padded = f"{Colors.BOLD}{padded}{Colors.RESET}"

                formatted_cells.append(padded)

        return "│" + "│".join(formatted_cells) + "│"


class ProgressBar:

    def __init__(self, total: int, width: int = 50, use_colors: bool = True):
        self.total = total
        self.width = width
        self.use_colors = use_colors and Colors.is_supported()

    def format(self, current: int, label: str = "") -> str:
        if self.total == 0:
            percentage = 100.0
            filled_width = self.width
        else:
            percentage = min(100.0, (current / self.total) * 100)
            filled_width = int((current / self.total) * self.width)

        empty_width = self.width - filled_width

        if self.use_colors:
            filled = f"{Colors.BG_GREEN}{' ' * filled_width}{Colors.RESET}"
            empty = f"{Colors.BG_RED}{' ' * empty_width}{Colors.RESET}"
            bar = f"[{filled}{empty}]"
        else:
            bar = f"[{'█' * filled_width}{'░' * empty_width}]"

        return f"{label} {bar} {percentage:5.1f}% ({current}/{self.total})"


class StatisticsFormatter:

    def __init__(self, use_colors: bool = True):
        self.use_colors = use_colors and Colors.is_supported()

    def format_success_rate(self, successful: int, total: int) -> str:
        if total == 0:
            return "N/A"

        rate = (successful / total) * 100

        if self.use_colors:
            if rate >= 80:
                color = Colors.GREEN
            elif rate >= 60:
                color = Colors.YELLOW
            else:
                color = Colors.RED

            return f"{color}{rate:.1f}%{Colors.RESET}"

        return f"{rate:.1f}%"

    def format_currency_rate(
        self,
        buy_rate: float,
        sell_rate: float,
        is_best_buy: bool = False,
        is_best_sell: bool = False,
    ) -> tuple:
        buy_str = format_rate(buy_rate)
        sell_str = format_rate(sell_rate)

        if self.use_colors:
            if is_best_buy:
                buy_str = f"{Colors.GREEN}{Colors.BOLD}{buy_str}{Colors.RESET}"
            if is_best_sell:
                sell_str = f"{Colors.GREEN}{Colors.BOLD}{sell_str}{Colors.RESET}"
        else:
            if is_best_buy:
                buy_str = f"★{buy_str}"
            if is_best_sell:
                sell_str = f"★{sell_str}"

        return buy_str, sell_str


class DisplayManager:

    def __init__(self, args):
        self.args = args
        self.quiet = getattr(args, "quiet", False)
        self.no_color = getattr(args, "no_color", False)
        self.use_colors = not self.no_color and Colors.is_supported()

        self.table_formatter = TableFormatter(self.use_colors)
        self.stats_formatter = StatisticsFormatter(self.use_colors)

    def print_header(self, title: str):
        if self.quiet:
            return

        width = 80
        border = "=" * width

        if self.use_colors:
            title = f"{Colors.BOLD}{Colors.BLUE}{title}{Colors.RESET}"

        title_display_width = len(title) - (len(title.encode()) - len(title))
        if hasattr(Colors, "_strip_ansi"):
            title_display_width = self.table_formatter._get_display_width(title)

        padding = max(0, width - title_display_width)
        left_pad = padding // 2
        right_pad = padding - left_pad

        print(border)
        print(f"{' ' * left_pad}{title}{' ' * right_pad}")
        print(border)

    def display_results(self, banks):
        if self.quiet:
            return

        self.print_header("🏦 Bank Exchange Rate Query Results")
        print(f"Query Time: {format_taipei()}")

        headers = [
            "Bank",
            "Code",
            "Currency",
            "Buy Rate",
            "Sell Rate",
            "Spread",
            "Spread%",
        ]
        rows = []

        for bank in banks:
            if hasattr(bank, "currencies") and bank.currencies:
                for currency in bank.currencies:
                    spread = currency.sell_rate - currency.buy_rate
                    spread_percent = (
                        (spread / currency.buy_rate * Decimal("100"))
                        if currency.buy_rate > 0
                        else Decimal("0")
                    )

                    rows.append(
                        [
                            bank.name,
                            bank.code,
                            currency.name,
                            format_rate(currency.buy_rate),
                            format_rate(currency.sell_rate),
                            format_rate(spread) if spread != 0 else "0.0000",
                            f"{spread_percent:.2f}%",
                        ]
                    )
            else:
                rows.append([bank.name, bank.code, "N/A", "N/A", "N/A", "N/A", "N/A"])

        table = self.table_formatter.format_table(headers, rows)
        print(table)

    def display_errors(self, errors):
        if self.quiet or not errors:
            return

        print("\n⚠️  Error Report")
        print("─" * 54)

        for i, error in enumerate(errors, 1):
            if self.use_colors:
                print(f"{Colors.RED}{i}. {error}{Colors.RESET}")
            else:
                print(f"{i}. {error}")

    def display_statistics(self, statistics):
        if self.quiet:
            return

        print("\n📊 Statistics Summary")
        print("─" * 54)

        print("────────────────────── Statistical Information ──────────────────────")

        headers = ["Item", "Value"]
        rows = [
            ["Total Banks", str(statistics["total_banks"])],
            ["Successful Banks", str(statistics["successful_banks"])],
            [
                "Success Rate",
                self.stats_formatter.format_success_rate(
                    statistics["successful_banks"], statistics["total_banks"]
                ),
            ],
            ["Total Exchange Rates", str(statistics["total_rates"])],
            ["Currency Types", str(statistics["currency_count"])],
            ["Supported Currencies", ", ".join(statistics["available_currencies"][:8])],
        ]

        if len(statistics["available_currencies"]) > 8:
            remaining = statistics["available_currencies"][8:]
            rows.append(["", ", ".join(remaining)])

        table = self.table_formatter.format_table(headers, rows)
        print(table)

        progress_bar = ProgressBar(
            statistics["total_banks"], width=50, use_colors=self.use_colors
        )
        bank_success_bar = progress_bar.format(
            statistics["successful_banks"], "Bank Success Rate"
        )
        print(f"\n{bank_success_bar}")

    def display_currency_comparison(self, all_currencies):
        if self.quiet or not all_currencies:
            return

        print("\n💱 Currency Exchange Rate Comparison")
        print("─" * 54)

        currency_groups = {}
        for bank_name, bank_code, currencies in all_currencies:
            for currency in currencies:
                if currency.name not in currency_groups:
                    currency_groups[currency.name] = []
                currency_groups[currency.name].append(
                    {
                        "bank_name": bank_name,
                        "bank_code": bank_code,
                        "buy_rate": currency.buy_rate,
                        "sell_rate": currency.sell_rate,
                    }
                )

        for currency_name, banks_data in currency_groups.items():
            if len(banks_data) <= 1 and not getattr(self.args, "show_single", False):
                continue

            print(f"\n{currency_name} Exchange Rate Comparison:")

            best_buy = max(banks_data, key=lambda x: x["buy_rate"])
            best_sell = min(banks_data, key=lambda x: x["sell_rate"])

            headers = ["Bank", "Code", "Buy Rate", "Sell Rate", "Spread", "Spread%"]
            rows = []

            for bank_data in sorted(
                banks_data, key=lambda x: x["buy_rate"], reverse=True
            ):
                buy_rate = bank_data["buy_rate"]
                sell_rate = bank_data["sell_rate"]
                spread = sell_rate - buy_rate
                spread_percent = (
                    (spread / buy_rate * Decimal("100")) if buy_rate > 0 else Decimal("0")
                )

                is_best_buy = bank_data == best_buy
                is_best_sell = bank_data == best_sell

                buy_str, sell_str = self.stats_formatter.format_currency_rate(
                    buy_rate, sell_rate, is_best_buy, is_best_sell
                )

                spread_str = format_rate(spread) if spread != 0 else "0.0000"
                spread_percent_str = f"{spread_percent:.2f}%"

                if self.use_colors and (is_best_buy or is_best_sell):
                    if is_best_buy:
                        spread_str = f"{Colors.GREEN}{spread_str}{Colors.RESET}"
                        spread_percent_str = (
                            f"{Colors.GREEN}{spread_percent_str}{Colors.RESET}"
                        )

                rows.append(
                    [
                        bank_data["bank_name"],
                        bank_data["bank_code"],
                        buy_str,
                        sell_str,
                        spread_str,
                        spread_percent_str,
                    ]
                )

            comparison_table = self.table_formatter.format_table(headers, rows)
            print(comparison_table)

            buy_diff = (
                best_buy["buy_rate"]
                - min(banks_data, key=lambda x: x["buy_rate"])["buy_rate"]
            )
            sell_diff = (
                max(banks_data, key=lambda x: x["sell_rate"])["sell_rate"]
                - best_sell["sell_rate"]
            )

            if buy_diff > 0 or sell_diff > 0:
                print(
                    f"Best Buy Rate: {best_buy['bank_name']} ({format_rate(best_buy['buy_rate'])})"
                )
                print(
                    f"Best Sell Rate: {best_sell['bank_name']} ({format_rate(best_sell['sell_rate'])})"
                )
                if buy_diff > 0:
                    print(f"Buy Rate Difference: {format_rate(buy_diff)}")
                if sell_diff > 0:
                    print(f"Sell Rate Difference: {format_rate(sell_diff)}")

    def display_bank_performance(self, banks):
        if self.quiet:
            return

        print("\n🏛️ Bank Performance Analysis")
        print("─" * 54)

        headers = ["Bank", "Code", "Currencies", "Status", "Average Spread"]
        rows = []

        for bank in banks:
            if hasattr(bank, "currencies") and bank.currencies:
                currency_count = len(bank.currencies)
                avg_spread = (
                    sum(c.sell_rate - c.buy_rate for c in bank.currencies)
                    / currency_count
                )
                status = (
                    f"{Colors.GREEN}✓ Active{Colors.RESET}"
                    if self.use_colors
                    else "✓ Active"
                )
            else:
                currency_count = 0
                avg_spread = 0
                status = (
                    f"{Colors.RED}✗ Failed{Colors.RESET}"
                    if self.use_colors
                    else "✗ Failed"
                )

            rows.append(
                [
                    bank.name,
                    bank.code,
                    str(currency_count),
                    status,
                    format_rate(avg_spread) if avg_spread != 0 else "N/A",
                ]
            )

        performance_table = self.table_formatter.format_table(headers, rows)
        print(performance_table)

    def print_footer(self):
        if self.quiet:
            return

        if self.use_colors:
            footer = f"{Colors.CYAN}Exchange Rate Query Completed{Colors.RESET}"
        else:
            footer = "Exchange Rate Query Completed"

        print(f"\n{footer}")
        print("─" * 54)
