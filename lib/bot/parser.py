import argparse
import re

from lib.object import MAX_TIMEOUT, validate_timeout

CURRENCY_RE = re.compile(r"^[A-Za-z]{3}$")


def _currency_code(value: str) -> str:
    code = value.strip().upper()
    if not CURRENCY_RE.match(code):
        raise argparse.ArgumentTypeError(f"Invalid currency code: {value}")
    return code


def _timeout_seconds(value: str) -> float:
    try:
        return validate_timeout(float(value))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def create_parser():
    parser = argparse.ArgumentParser(
        description="Taiwan Bank Exchange Rate Query System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  %(prog)s                                    # Query all banks for all currencies
  %(prog)s --banks taiwan sinopac            # Query Bank of Taiwan and SinoPac
  %(prog)s --currencies USD EUR JPY          # Query only USD, EUR, JPY
  %(prog)s --output rates.csv                # Save results to a CSV file
  %(prog)s --quiet --save                    # Quiet mode and auto save
  %(prog)s --verbose --log-level DEBUG       # Verbose debug logging
        """,
    )

    parser.add_argument(
        "--banks",
        "-b",
        nargs="+",
        choices=["taiwan", "sinopac", "cathay", "post", "ctbc"],
        help="Select banks to query (default: all)",
    )

    parser.add_argument(
        "--currencies",
        "-c",
        nargs="+",
        type=_currency_code,
        help="Select currency codes to query (e.g.: USD EUR JPY)",
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--output", "-o", help="Specify output file name")
    output_group.add_argument(
        "--save",
        "-s",
        action="store_true",
        help="Auto save results to file (using timestamp naming)",
    )

    parser.add_argument(
        "--quiet", "-q", action="store_true", help="Quiet mode (no screen output)"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Verbose output mode"
    )
    parser.add_argument(
        "--show-single",
        action="store_true",
        help="Show currencies provided by a single bank in the comparison view",
    )
    parser.add_argument(
        "--timeout",
        type=_timeout_seconds,
        default=15.0,
        help=f"HTTP timeout in seconds (default: 15, max: {MAX_TIMEOUT:g})",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Set log level (default: INFO)",
    )
    parser.add_argument("--log-file", help="Specify log file")
    parser.add_argument(
        "--no-color", action="store_true", help="Disable colored output"
    )

    return parser
