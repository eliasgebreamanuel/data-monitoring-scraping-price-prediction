"""
Tomassini wardrobes scraper. Fetches listing pages, then each product detail, and returns complete Products.
"""

import logging
import time
from urllib.parse import urljoin

import config
from src.fetcher import get_html
from src.parsers.tomassini_parsers import parse_detail_page, parse_listing_page
from src.product_model import Product
from src.bot_skeleton import BotSkeleton

logger = logging.getLogger(__name__)

DELAY_BETWEEN_REQUESTS_SEC = 1.0


def _get_supplier_config() -> dict:
    """First supplier from config (tomassini_wardrobes for this sprint)."""
    if not config.SUPPLIER_WEBSITES:
        raise ValueError("No supplier configured in config.SUPPLIER_WEBSITES")
    return config.SUPPLIER_WEBSITES[0]


def _listing_url(site: dict, page: int) -> str:
    """Build listing URL for given 1-based page."""
    base = site["base_url"]
    path = site["listing_path"]
    url = urljoin(base, path)
    if page > 1:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}page={page}"
    return url


class TomassiniBot(BotSkeleton):
    """Scrapes Tomassini wardrobes: listing pages → product URLs → detail pages → Products."""

    def execute(self) -> list[Product]:
        site = _get_supplier_config()
        supplier_key = site["name"]
        base_url = site["base_url"]
        product_urls: list[str] = []

        for page in range(1, config.LISTING_PAGES_TO_SCRAPE + 1):
            url = _listing_url(site, page)
            html = get_html(url)
            time.sleep(DELAY_BETWEEN_REQUESTS_SEC)
            items = parse_listing_page(html, base_url)
            for item in items:
                u = item.get("url")
                if u and u not in product_urls:
                    product_urls.append(u)

        products: list[Product] = []
        for url in product_urls:
            try:
                html = get_html(url, base_url=base_url)
                time.sleep(DELAY_BETWEEN_REQUESTS_SEC)
                product = parse_detail_page(html, url)
                if product and product.is_complete():
                    products.append(product)
            except Exception as e:
                logger.warning("Skip product %s: %s", url, e)

        logger.info("Tomassini scrape finished: %d complete products from %s", len(products), supplier_key)
        return products
