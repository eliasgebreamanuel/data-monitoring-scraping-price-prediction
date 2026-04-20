"""
Natuzzi listing and product-detail parsers.
Parses HTML (from undetected-chromedriver or Selenium) into product URLs or Product.
"""

import json
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

import config
from src.product_model import Product

logger = logging.getLogger(__name__)


def _text(tag) -> str:
    if tag is None:
        return ""
    return (tag.get_text(strip=True) or "").strip()


def _normalise_url(url: str, base_url: str) -> str:
    u = url.strip()
    if not u:
        return ""
    u = urljoin(base_url, u)
    parsed = urlparse(u)
    path = parsed.path.rstrip("/")
    return f"{parsed.scheme or 'https'}://{parsed.netloc}{path}" if parsed.netloc else u


def _is_product_url(href: str, base_url: str) -> bool:
    """True if href looks like a product detail URL (not a category or listing ``/p/N`` pager)."""
    if not href or config.NATUZZI_URL_PATH_SHOP not in href:
        return False
    full = urljoin(base_url, href)
    path = urlparse(full).path.strip("/")
    parts = [p for p in path.split("/") if p]
    if config.NATUZZI_PATH_SEGMENT_SHOP not in parts:
        return False
    idx = parts.index(config.NATUZZI_PATH_SEGMENT_SHOP)
    after_shop = parts[idx + 1 :]
    # Listing pagination looks like .../na-living-lighting/p/2 (not a PDP)
    if len(after_shop) >= 2 and after_shop[-2] == "p" and after_shop[-1].isdigit():
        return False
    return len(after_shop) >= config.NATUZZI_PRODUCT_URL_MIN_SEGMENTS_AFTER_SHOP


def _name_fallback_from_url(product_url: str) -> str:
    """Title-case slug from URL when headings are empty (Tomassini-style)."""
    slug = (product_url or "").rstrip("/").split("/")[-1]
    if not slug or slug.isdigit():
        return ""
    return slug.replace("-", " ").strip().title()


def listing_page_has_load_more_button(html: str) -> bool:
    """True if HTML still contains a visible ``Load more`` pattern (FlareSolverr cannot click it)."""
    if not (html or "").strip():
        return False
    soup = BeautifulSoup(html, "html.parser")
    for btn in soup.find_all("button"):
        if "load more" in _text(btn).lower():
            return True
    return False


def parse_landing_page(html: str, base_url: str) -> list[dict]:
    """
    Parse Natuzzi Italia landing page for category/listing links (Sofa, Bed, Dining, etc.).
    Returns list of dicts with 'url' and 'name' for each category listing page.
    """
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    results: list[dict] = []
    for a in soup.select(f'a[href*="{config.NATUZZI_URL_PATH_SHOP_BRAND}"]'):
        href = a.get("href") or ""
        url = _normalise_url(href, base_url)
        if not url or url in seen:
            continue
        path = urlparse(url).path.strip("/")
        parts = [p for p in path.split("/") if p]
        if config.NATUZZI_PATH_SEGMENT_SHOP not in parts or config.NATUZZI_PATH_SEGMENT_BRAND not in parts:
            continue
        idx = parts.index(config.NATUZZI_PATH_SEGMENT_BRAND)
        after_brand = parts[idx + 1 :]
        if not after_brand:
            continue
        # Skip pure "na-living" or "na-dining" if we want only subcategories; include both for coverage
        seen.add(url)
        results.append({"url": url, "name": _text(a) or after_brand[-1]})
    logger.info("Parsed Natuzzi landing: %d category/listing links", len(results))
    return results


def parse_listing_page(html: str, base_url: str) -> list[dict]:
    """
    Parse a Natuzzi category listing page. Returns list of dicts with at least 'url'.
    """
    soup = BeautifulSoup(html, "html.parser")
    seen: set[str] = set()
    results: list[dict] = []
    for a in soup.select(f'a[href*="{config.NATUZZI_URL_PATH_SHOP}"]'):
        href = a.get("href") or ""
        if not _is_product_url(href, base_url):
            continue
        url = _normalise_url(href, base_url)
        if not url or url in seen:
            continue
        seen.add(url)
        results.append({"url": url, "name": _text(a)})
    logger.info("Parsed Natuzzi listing: %d product links", len(results))
    return results


def parse_listing_pagination_urls(html: str, listing_url: str, base_url: str) -> list[str]:
    """
    Natuzzi listing pages may expose numbered URLs ``.../category/p/N`` in the footer nav.
    Returns ordered unique URLs ``[root, root/p/2, ...]`` where ``root`` has no ``/p/N`` suffix.
    """
    listing_url = (listing_url or "").split("#")[0].strip()
    if not listing_url:
        return []
    parsed = urlparse(listing_url)
    path = (parsed.path or "").rstrip("/")
    path_no_page = re.sub(r"/p/\d+$", "", path, flags=re.I) or "/"
    if not path_no_page.startswith("/"):
        path_no_page = "/" + path_no_page.lstrip("/")
    if parsed.netloc:
        root = f"{parsed.scheme}://{parsed.netloc}{path_no_page}"
    else:
        root = _normalise_url(path_no_page, base_url)

    prefix = path_no_page.rstrip("/")
    by_n: dict[int, str] = {}
    soup = BeautifulSoup(html, "html.parser")
    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").split("#")[0].strip()
        if not href:
            continue
        full = urljoin(base_url, href)
        fp = urlparse(full)
        pth = (fp.path or "").rstrip("/")
        m = re.match(re.escape(prefix) + r"/p/(\d+)$", pth, re.I)
        if not m:
            continue
        n = int(m.group(1))
        if n <= 1:
            continue
        canon = f"{fp.scheme}://{fp.netloc}{pth}" if fp.netloc else _normalise_url(pth, base_url)
        by_n[n] = canon
    out = [root]
    for n in sorted(by_n):
        out.append(by_n[n])
    if len(out) > 1:
        logger.info("Parsed Natuzzi listing pagination: %d page URLs", len(out))
    return out


def parse_detail_page(html: str, product_url: str) -> Product | None:
    """
    Parse a Natuzzi product detail page into a Product (Tomassini-style leniency):
    missing dimension, price, gallery images, or long description become empty strings / [];
    returns None only when there is no usable identity (no name and no SKU from URL).
    """
    soup = BeautifulSoup(html, "html.parser")

    name = ""
    for sel in config.NATUZZI_NAME_SELECTORS:
        for el in soup.select(sel):
            t = _text(el)
            if not t or len(t) > config.NATUZZI_NAME_MAX_LEN or any(s in t.lower() for s in config.NATUZZI_SKIP_TITLE_PHRASES):
                continue
            name = t
            break
        if name:
            break
    if not name:
        for h2 in soup.select("h2"):
            t = _text(h2)
            if t and len(t) < config.NATUZZI_NAME_H2_FALLBACK_MAX_LEN and not any(s in t.lower() for s in config.NATUZZI_SKIP_TITLE_PHRASES):
                name = t
                break
    if not name:
        name = _name_fallback_from_url(product_url)

    description = ""
    for sel in config.NATUZZI_DESCRIPTION_SELECTORS:
        for el in soup.select(sel)[: config.NATUZZI_DESCRIPTION_SELECTOR_TOP_N]:
            t = _text(el)
            if len(t) > config.NATUZZI_DESCRIPTION_MIN_LEN:
                description = t
                break
        if description:
            break
    if not description:
        body = _text(soup.find("main")) or _text(soup.find("article")) or soup.get_text()
        if len(body) > config.NATUZZI_DESCRIPTION_FALLBACK_MIN_BODY_LEN:
            description = body[: config.NATUZZI_DESCRIPTION_FALLBACK_MAX_LEN].strip()
    if not description:
        logger.debug("Natuzzi detail no description text: %s", product_url)

    dimension = ""
    body_text = soup.get_text()

    # Try window.__DATA__.products.dimensions or presets (initial JSON payload)
    for script in soup.select("script"):
        raw = script.get_text() or ""
        idx = -1
        for marker in config.NATUZZI_DATA_SCRIPT_MARKERS:
            idx = raw.find(marker)
            if idx >= 0:
                break
        if idx < 0:
            continue
        start = raw.find("{", idx)
        if start < 0:
            continue
        depth = 0
        end = start
        for i in range(start, len(raw)):
            if raw[i] == "{":
                depth += 1
            elif raw[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if depth != 0:
            continue
        try:
            data = json.loads(raw[start:end])
        except (json.JSONDecodeError, TypeError):
            continue
        products = data.get(config.NATUZZI_JSON_PRODUCTS_KEY) if isinstance(data, dict) else None
        if isinstance(products, dict):
            dims = products.get(config.NATUZZI_JSON_DIMENSIONS_KEY)
            if isinstance(dims, dict) and dims:
                parts = []
                for k in config.NATUZZI_DIMENSION_KEYS:
                    v = dims.get(k)
                    if v is not None and str(v).strip():
                        parts.append(str(v).strip())
                if parts:
                    dimension = config.NATUZZI_DIMENSION_JOIN_CM.join(parts) if any("cm" in p for p in parts) else config.NATUZZI_DIMENSION_JOIN_X.join(parts) + config.NATUZZI_DIMENSION_SUFFIX_CM
            if not dimension:
                for child in products.get(config.NATUZZI_JSON_CHILDREN_KEY) or []:
                    if not isinstance(child, dict):
                        continue
                    dims = child.get(config.NATUZZI_JSON_DIMENSIONS_KEY) or child.get(config.NATUZZI_JSON_SCHEMATICS_KEY)
                    if isinstance(dims, dict) and dims:
                        parts = [str(dims.get(k)).strip() for k in config.NATUZZI_DIMENSION_KEYS if dims.get(k)]
                        if parts:
                            dimension = config.NATUZZI_DIMENSION_JOIN_X.join(parts) + config.NATUZZI_DIMENSION_SUFFIX_CM
                            break
                    acc = child.get(config.NATUZZI_JSON_DIMENSIONS_KEY)
                    acc = acc if isinstance(acc, dict) else None
                    if acc:
                        for key, val in (acc.items() if isinstance(acc, dict) else []):
                            if isinstance(val, str) and ("cm" in val or "x" in val):
                                dimension = val
                                break
                    if dimension:
                        break
            if not dimension:
                for preset in products.get(config.NATUZZI_JSON_PRESETS_KEY) or []:
                    if isinstance(preset, dict):
                        d = preset.get(config.NATUZZI_JSON_DIMENSION_KEY) or preset.get(config.NATUZZI_JSON_DIMENSIONS_KEY) or ""
                        if isinstance(d, str) and ("cm" in d or "x" in d):
                            dimension = d.strip()
                            break
        if dimension:
            break

    for script in soup.select(config.NATUZZI_LD_JSON_SCRIPT_SELECTOR):
        try:
            data = json.loads(script.get_text())
            if isinstance(data, dict) and data.get(config.NATUZZI_LD_JSON_TYPE_KEY) == config.NATUZZI_LD_JSON_TYPE_PRODUCT:
                for key in config.NATUZZI_LD_JSON_DIMENSION_KEYS:
                    val = data.get(key)
                    if isinstance(val, str) and ("cm" in val or "x" in val):
                        dimension = val
                        break
                if not dimension and all(k in data for k in config.NATUZZI_LD_JSON_WDH_KEYS):
                    w, d, h = (data.get(k) for k in config.NATUZZI_LD_JSON_WDH_KEYS)
                    if w is not None and d is not None and h is not None:
                        dimension = f"{w} x {d} x {h} cm"
                        break
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get(config.NATUZZI_LD_JSON_TYPE_KEY) == config.NATUZZI_LD_JSON_TYPE_PRODUCT:
                        for key in config.NATUZZI_LD_JSON_DIMENSION_KEYS:
                            val = item.get(key)
                            if isinstance(val, str) and ("cm" in val or "x" in val):
                                dimension = val
                                break
                        if dimension:
                            break
        except Exception:
            pass
        if dimension:
            break
    if not dimension:
        preset_dim = soup.select_one(", ".join(config.NATUZZI_DIMENSION_PRESET_SELECTORS))
        if preset_dim:
            t = _text(preset_dim)
            if t and ("cm" in t or "x" in t):
                dimension = t.strip()
        if not dimension:
            presets = soup.select_one(config.NATUZZI_DIMENSION_PRESETS_CONTAINER)
            if presets:
                preset_text = presets.get_text()
                for pattern in config.NATUZZI_DIMENSION_REGEX_PRESET:
                    m = re.search(pattern, preset_text, re.IGNORECASE)
                    if m:
                        dimension = (m.group(0) if m.lastindex != 1 else m.group(1)).strip()
                        break
        if not dimension:
            for pattern in config.NATUZZI_DIMENSION_REGEX_BODY:
                m = re.search(pattern, body_text, re.IGNORECASE | re.DOTALL)
                if m:
                    raw = (m.group(0) if m.lastindex and m.lastindex > 1 else m.group(1)).strip()
                    dimension = raw.split(".")[0].split(",")[0].strip()
                    if len(dimension) > config.NATUZZI_DIMENSION_MIN_STR_LEN:
                        break
    if not dimension:
        logger.debug("Natuzzi detail no dimension text: %s", product_url)

    unit_price = ""
    for sel in config.NATUZZI_PRICE_SELECTORS:
        el = soup.select_one(sel)
        if el:
            t = _text(el)
            if t and re.search(config.NATUZZI_PRICE_REGEX, t, re.I):
                unit_price = t
                break
    if not unit_price or re.match(config.NATUZZI_PRICE_EMPTY_REGEX, unit_price):
        if re.search(config.NATUZZI_PRICE_ON_REQUEST_REGEX, body_text, re.I):
            unit_price = config.NATUZZI_PRICE_ON_REQUEST_LABEL
        else:
            unit_price = ""
            logger.debug("Natuzzi detail no list price: %s", product_url)

    material_images: list[str] = []
    seen_img: set[str] = set()
    for sel in config.NATUZZI_IMAGE_SELECTORS:
        for img in soup.select(sel):
            for attr in config.NATUZZI_IMAGE_ATTRS:
                raw = img.get(attr) or ""
                if not raw or raw.startswith("data:"):
                    continue
                url = raw.split(",")[0].strip().split(" ")[0].strip()
                if url.startswith("//"):
                    url = "https:" + url
                elif url.startswith("/"):
                    url = urljoin(product_url, url)
                if url and url not in seen_img:
                    seen_img.add(url)
                    material_images.append(url)
        if material_images:
            break
    if not material_images:
        logger.debug("Natuzzi detail no gallery images: %s", product_url)

    sku = ""
    path = urlparse(product_url).path.strip("/")
    if path:
        sku = path.split("/")[-1]
    for sel in config.NATUZZI_SKU_SELECTORS:
        el = soup.select_one(sel)
        if el:
            sku = next((el.get(a) for a in config.NATUZZI_SKU_ATTRS if el.get(a)), None) or _text(el) or ""
            sku = (sku or "").strip()
            if sku:
                break
    if not sku:
        logger.debug("Natuzzi detail no explicit sku field: %s", product_url)

    if not (name.strip() or sku.strip()):
        logger.warning("Natuzzi detail missing name and sku: %s", product_url)
        return None

    # Category = nav level (e.g. Living, Dining); sub_category = listing segment (e.g. Divani, Tavoli)
    category = ""
    sub_category = ""
    path_segments = [p for p in urlparse(product_url).path.strip("/").split("/") if p]
    if config.NATUZZI_PATH_SEGMENT_BRAND in path_segments:
        idx = path_segments.index(config.NATUZZI_PATH_SEGMENT_BRAND)
        if idx + 1 < len(path_segments):
            slug = path_segments[idx + 1]
            base = slug[len(config.NATUZZI_PATH_SLUG_PREFIX) :] if slug.startswith(config.NATUZZI_PATH_SLUG_PREFIX) else slug
            parts = base.split("-")
            if parts:
                category = parts[0].title()
            if len(parts) >= 2:
                sub_category = " ".join(p.title() for p in parts[1:])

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
