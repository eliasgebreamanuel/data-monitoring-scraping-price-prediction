"""
Run Natuzzi scraper.
Output: output/natuzzi_editions.csv
Use --headed to show browser window if headless is still blocked.
"""

import argparse
import logging
import sys

from src.csv_export import write_products_csv
from src.natuzzi_bot import NatuzziBot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    stream=sys.stdout,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Natuzzi scraper")
    parser.add_argument("--headed", action="store_true", default=True, help="Show browser")
    parser.add_argument("--headless", action="store_true", help="Run headless (may be blocked more often)")
    args = parser.parse_args()

    try:
        from src.natuzzi_bot import _get_natuzzi_config
        site = _get_natuzzi_config()
    except ValueError as e:
        logging.error("%s", e)
        sys.exit(1)
    supplier_key = site["name"]

    bot = NatuzziBot(headed=args.headed and not args.headless)
    bot.start()
    try:
        products = bot.execute()
        path = write_products_csv(products, supplier_key)
        print(f"Done. Wrote {len(products)} products to {path}")
    finally:
        bot.stop()


if __name__ == "__main__":
    main()
