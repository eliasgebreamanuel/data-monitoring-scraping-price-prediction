import logging
import sys
from src.csv_export import write_products_csv
from src.kerasan_bot import KerasanBot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

def main():
    bot = KerasanBot()
    bot.start()
    try:
        products = bot.execute()
        path = write_products_csv(products, "kerasan")
        print(f"Done. Wrote {len(products)} products to {path}")
    finally:
        bot.stop()

if __name__ == "__main__":
    main()