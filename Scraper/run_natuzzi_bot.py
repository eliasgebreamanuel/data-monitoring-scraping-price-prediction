"""
Run Natuzzi scraper.
Output: output/natuzzi_editions.csv

Prerequisites (venv): pip install -r Scraper/requirements.txt
Either Chrome/Chromium + Selenium, or a running FlareSolverr:

  export FLARESOLVERR_URL=http://127.0.0.1:8191/v1
  docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest

If Natuzzi times out, raise limits (optional):

  export FLARESOLVERR_MAX_TIMEOUT_MS=180000
  export FLARESOLVERR_HTTP_TIMEOUT_SEC=200

Use --headed to show the browser (default). Use --headless to hide it (may be blocked more often).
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
    except KeyboardInterrupt:
        logging.info("Interrupted by user; partial CSV may be missing.")
        raise SystemExit(130) from None
    finally:
        bot.stop()


if __name__ == "__main__":
    main()
