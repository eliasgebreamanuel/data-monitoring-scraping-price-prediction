"""
Tomassini scraper: optional EN hub (e.g. /en/outdoor) → category listing URLs, then full pagination
per category; or a single ``listing_path`` / explicit ``listing_paths``. Then product detail pages.
"""

import logging
import time
from urllib.parse import urljoin

import config
from src.fetcher import get_html
from src.scraper_method_trace import trace_calls
from src.parsers.tomassini_parsers import (
    parse_detail_page,
    parse_listing_hub_category_urls,
    parse_listing_max_page,
    parse_listing_page,
)
from src.product_model import Product
from src.bot_skeleton import BotSkeleton

logger = logging.getLogger(__name__)

DELAY_BETWEEN_REQUESTS_SEC = 1.0


@trace_calls(logger)
def _get_supplier_config() -> dict:
    """First supplier from config (tomassini_wardrobes for this sprint)."""
    if not config.SUPPLIER_WEBSITES:
        raise ValueError("No supplier configured in config.SUPPLIER_WEBSITES")
    return config.SUPPLIER_WEBSITES[0]


def _paged_listing_url(listing_root: str, page: int) -> str:
    """Append ``?page=`` / ``&page=`` for 2+; ``listing_root`` is already absolute."""
    if page <= 1:
        return listing_root
    sep = "&" if "?" in listing_root else "?"
    return f"{listing_root}{sep}page={page}"


@trace_calls(logger)
def _resolve_tomassini_listing_roots(site: dict, base_url: str) -> list[str]:
    """
    Ordered listing base URLs: explicit ``listing_paths`` (if non-empty), else hub carousel,
    else single ``listing_path``.
    """
    paths = site.get("listing_paths")
    if paths and isinstance(paths, (list, tuple)):
        out = [urljoin(base_url, str(p).strip()) for p in paths if str(p).strip()]
        if out:
            logger.info("Tomassini: using %d roots from listing_paths", len(out))
            return out

    hub = (site.get("listing_hub_path") or "").strip()
    if hub:
        hub_url = urljoin(base_url, hub)
        html = get_html(hub_url)
        time.sleep(DELAY_BETWEEN_REQUESTS_SEC)
        roots = parse_listing_hub_category_urls(html, base_url)
        if roots:
            logger.info("Tomassini: using %d roots from listing_hub_path %s", len(roots), hub_url)
            return roots
        logger.warning("Tomassini hub %s returned no category links; falling back", hub_url)

    lp = (site.get("listing_path") or "").strip()
    if not lp:
        raise ValueError("Tomassini supplier needs listing_paths, listing_hub_path, or listing_path")
    return [urljoin(base_url, lp)]


class TomassiniBot(BotSkeleton):
    """Scrapes Tomassini: listing hub or path(s) → paginated listings → product details → Products."""

    @trace_calls(logger)
    def execute(self) -> list[Product]:
        config.log_config_access_snapshot()
        site = _get_supplier_config()
        supplier_key = site["name"]
        base_url = site["base_url"]
        product_urls: list[str] = []

        listing_roots = _resolve_tomassini_listing_roots(site, base_url)
        cap = int(getattr(config, "TOMASSINI_LISTING_MAX_PAGES_CAP", 0) or 0)

        for ri, listing_root in enumerate(listing_roots):
            page1_url = _paged_listing_url(listing_root, 1)
            html = get_html(page1_url)
            time.sleep(DELAY_BETWEEN_REQUESTS_SEC)
            max_page = parse_listing_max_page(html, base_url)
            if cap > 0:
                max_page = min(max_page, cap)
            logger.info(
                "Tomassini listing [%d/%d] %s: pages 1-%s (cap=%s)",
                ri + 1,
                len(listing_roots),
                listing_root,
                max_page,
                cap if cap > 0 else "none",
            )

            for page in range(1, max_page + 1):
                url = _paged_listing_url(listing_root, page)
                if page > 1:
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
                logger.exception(
                    "TomassiniBot.execute: per-product fetch/parse failed (continuing) | url=%s | error_type=%s | error=%s",
                    url,
                    type(e).__name__,
                    e,
                )

        logger.info("Tomassini scrape finished: %d complete products from %s", len(products), supplier_key)
        return products
