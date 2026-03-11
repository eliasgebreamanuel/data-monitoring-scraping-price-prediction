"""
Entrypoint: run Tomassini bot and write output/tomassini_wardrobes.csv.
"""

import logging
import sys

import config
from src.csv_export import write_products_csv
from src.tomassini_bot import TomassiniBot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    stream=sys.stdout,
)


def main() -> None:
    if not config.SUPPLIER_WEBSITES:
        logging.error("No supplier configured")
        sys.exit(1)
    supplier_key = config.SUPPLIER_WEBSITES[0]["name"]

    bot = TomassiniBot()
    bot.start()
    try:
        products = bot.execute()
        path = write_products_csv(products, supplier_key)
        print(f"Done. Wrote {len(products)} products to {path}")
    finally:
        bot.stop()


if __name__ == "__main__":
    main()
