"""
Tomassini listing and product-detail parsers.
Single responsibility: parse HTML into product URLs (listing) or Product (detail).
"""

import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.product_model import Product

logger = logging.getLogger(__name__)


def parse_listing_page(html: str, base_url: str) -> list[dict]:
    """
    Parse a Tomassini wardrobes listing page. Returns list of dicts with at least
    'url'; optional 'name', 'price', 'description_short' from the card.
    """
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.js-product-miniature")
    results = []
    for article in articles:
        link_el = article.select_one("a.thumbnail.product-thumbnail")
        if not link_el or not link_el.get("href"):
            logger.debug("Skipping product card: no thumbnail link")
            continue
        url = urljoin(base_url, link_el["href"])
        name_el = article.select_one(".product-title a:not(.product-brand)")
        if not name_el:
            name_el = article.select_one(".product-title a")
        name = (name_el.get_text(strip=True) or "").strip()
        price_el = article.select_one(".product-price[content]")
        if price_el and price_el.get("content"):
            price = price_el.get_text(strip=True) or ""
        else:
            preventivo = article.select_one("a.preventivo")
            price = preventivo.get_text(strip=True) if preventivo else ""
        desc_el = article.select_one(".product-description-short a")
        description_short = (desc_el.get_text(strip=True) or "").strip() if desc_el else ""
        results.append({
            "url": url,
            "name": name,
            "price": price,
            "description_short": description_short,
        })
    logger.info("Parsed listing page: %d product links", len(results))
    return results


def _text(soup_el) -> str:
    """Get stripped text from a tag or None."""
    if soup_el is None:
        return ""
    return (soup_el.get_text(strip=True) or "").strip()


def _first_match(pattern: re.Pattern, text: str) -> str:
    m = pattern.search(text)
    return m.group(1).strip() if m else ""


def parse_detail_page(html: str, product_url: str) -> Product | None:
    """
    Parse a Tomassini product detail page into a Product. Returns None if any
    required field cannot be extracted (incomplete product → skip).
    """
    soup = BeautifulSoup(html, "html.parser")

    name_el = soup.select_one("h1.page-title")
    name = _text(name_el) if name_el else ""
    if not name:
        logger.warning("Detail page missing name: %s", product_url)
        return None

    desc_short_el = soup.select_one("[id^='product-description-short']")
    description_short = _text(desc_short_el) if desc_short_el else ""
    # Description: direct #description, or tab-based (.tab-pane#description), or inside .product-description
    desc_tab = (
        soup.select_one("#description .rte-content")
        or soup.select_one(".tab-pane#description .rte-content")
        or soup.select_one("#description .product-description .rte-content")
        or soup.select_one(".tab-pane.active .product-description .rte-content")
    )
    description_full = _text(desc_tab) if desc_tab else ""
    description = description_full or description_short
    if not description:
        logger.warning("Detail page missing description: %s", product_url)
        return None

    dimension = ""
    if description_full:
        # Primary: "Dimensions: cm.xxx" or "Dimension: ..." on one line
        dim_match = re.search(
            r"Dimensions?:\s*([^\n<]+)",
            description_full,
            re.IGNORECASE,
        )
        if dim_match:
            raw = dim_match.group(1).strip()
            dimension = re.split(
                r"\s*Internal equipment\s*|\s*Conditions\s*|Are you looking|\s*Terms\s*",
                raw,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip()
        # Fallback: page has "dimensions and configurations" / sizes in text, e.g. "Inch. 107\" x 24\" x 114\" (cm.272,5x61x290h)" or "cm.302,5x61x258h"
        if not dimension:
            # Match (cm.WxHxD or cm.WxH) or standalone cm.WxHxDh (strict, no spaces in numbers)
            cm_match = re.search(
                r"\(?\s*cm\.\s*(\d+[,.]?\d*x\d+[,.]?\d*x?\d*[,.]?\d*h?)\s*\)?",
                description_full,
                re.IGNORECASE,
            )
            if cm_match:
                dimension = "cm." + cm_match.group(1).strip()
            else:
                # "Inch. XX" x YY" x ZZ" (cm....)" block (tab/detail pages)
                inch_match = re.search(
                    r"Inch\.\s*\d+[\"']?\s*x\s*\d+[\"']?\s*x\s*\d+[\"']?\s*\(cm\.[^)]+\)",
                    description_full,
                    re.IGNORECASE,
                )
                if inch_match:
                    dimension = re.split(
                        r"\s*Are you looking|Contact us",
                        inch_match.group(0),
                        maxsplit=1,
                        flags=re.IGNORECASE,
                    )[0].strip()
                else:
                    # Permissive: first parenthesized (cm. ... ) with spaces/slashes, e.g. (cm.3 302.5 x 61.5/64.4 x 258h)
                    cm_relaxed = re.search(r"\(\s*cm\.\s*([^)]+)\)", description_full, re.IGNORECASE)
                    if cm_relaxed:
                        dimension = ("cm." + cm_relaxed.group(1).strip()).strip()
    if not dimension:
        logger.warning("Detail page missing dimension: %s", product_url)
        return None

    price_el = soup.select_one(".product-price.current-price-value")
    if price_el and price_el.get("content"):
        unit_price = (price_el.get_text(strip=True) or "").strip()
    else:
        unit_price = ""
    if not unit_price or unit_price in ("0", "€0.00", "0.00", "€0"):
        logger.warning("Detail page missing or zero unit_price: %s", product_url)
        return None

    # Collect all product images (swiper gallery, .product-lmage-large, or legacy #product-images-large)
    material_images: list[str] = []
    selectors = [
        "#swiper-wrapper-column-images .swiper-slide img",
        "#swiper-wrapper-column-images img",
        ".product-lmage-large img",  # site typo: lmage
        "#product-images-large img",
    ]
    seen: set[str] = set()
    for selector in selectors:
        for img in soup.select(selector):
            for attr in ("src", "data-src"):
                url = img.get(attr) or ""
                if not url or url.startswith("data:"):
                    continue
                if url.startswith("//"):
                    url = "https:" + url
                elif url.startswith("/"):
                    url = urljoin(product_url, url)
                if url and url not in seen:
                    seen.add(url)
                    material_images.append(url)
        if material_images:
            break
    if not material_images:
        logger.warning("Detail page missing material_images: %s", product_url)
        return None

    id_input = soup.select_one('input[name="id_product"]')
    sku = (id_input.get("value") or "").strip() if id_input else ""
    if not sku:
        match = re.search(r"-p-(\d+)\.html", product_url)
        sku = match.group(1) if match else ""
    if not sku:
        logger.warning("Detail page missing sku: %s", product_url)
        return None

    # Breadcrumb: nav.breadcrumb ol li → Home, category (e.g. Wardrobes), sub_category (e.g. Hinged door wardrobes), product name
    category = ""
    sub_category = ""
    breadcrumb_nav = soup.select_one("nav.breadcrumb ol") or soup.select_one(".breadcrumb ol")
    if breadcrumb_nav:
        items = [_text(li) for li in breadcrumb_nav.select("li")]
        if len(items) >= 2:
            category = items[1]
        if len(items) >= 3:
            sub_category = items[2]

    return Product(
        name=name,
        description=description,
        dimension=dimension,
        unit_price=unit_price,
        material_images=material_images,
        material_url=product_url,
        sku=sku,
        category=category,
        sub_category=sub_category,
    )
