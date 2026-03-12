"""
Write scraped products to one CSV per supplier under output/.
"""

import csv
import logging
from pathlib import Path

from src.product_model import Product

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
FIELDNAMES = list(Product.__dataclass_fields__.keys())


def write_products_csv(products: list[Product], supplier_key: str) -> Path:
    """
    Write products to output/{supplier_key}.csv. Creates output/ if needed.
    Returns the path of the written file.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / f"{supplier_key}.csv"
    rows = [p.to_row() for p in products]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    logger.info("Wrote %d products to %s", len(products), path)
    return path
