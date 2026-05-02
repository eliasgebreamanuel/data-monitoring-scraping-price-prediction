"""
Supplier and scraper configuration.
URLs and site list live here; no hardcoded values in bot code.
"""

import logging

# Each entry: name (slug for output), base_url, listing_path.
# Tomassini: ``listing_paths`` (non-empty) is used first — every path is a full listing category
# (wardrobes, sofas, …), each paginated to the last ``nav.pagination`` page. Alternatively set
# ``listing_hub_path`` (e.g. ``/en/outdoor``) to discover links from the hub HTML, or a single
# ``listing_path`` for one category only.
# Natuzzi: non-empty ``listing_paths`` is used first (Tomassini-style). Site uses Cloudflare;
# bot uses FlareSolverr or undetected-chromedriver. Listings may use "Load more" (browser) and/or ``/p/N`` (Flare).
SUPPLIER_WEBSITES = [
    {
        "name": "tomassini_wardrobes",
        "base_url": "https://www.tomassini.com",
        "listing_hub_path": None,
        "listing_paths": [
            "/en/sofas-and-armchairs",
            "/en/wardrobes",
            "/en/kitchens",
            "/en/outdoor",
            "/en/beds-and-bedrooms",
            "/en/tables-and-coffee-tables",
            "/en/chairs-and-stools",
            "/en/modern-living-rooms",
            "/en/lighting",
            "/en/bathroom-furniture",
            "/en/office-furniture",
            "/en/complements-and-accessories",
            "/en/children-s-bedrooms",
        ],
        "listing_path": "/en/wardrobes",
    },
    {
        "name": "natuzzi_editions",
        "base_url": "https://www.natuzzi.com",
        "landing_path": "/us/en/natuzzi-italia",
        "listing_path": "/us/en/shop/natuzzi-italia/na-living-armchairs",
        "listing_paths": [
            "/us/en/shop/natuzzi-italia/na-living-sofas-sectionals",
            "/us/en/shop/natuzzi-italia/na-living-sleeper-sofas",
            "/us/en/shop/natuzzi-italia/na-living-armchairs",
            "/us/en/shop/natuzzi-italia/na-living-systems-bookcases",
            "/us/en/shop/natuzzi-italia/na-living-coffee-tables-consoles",
            "/us/en/shop/natuzzi-italia/na-living-lighting",
            "/us/en/shop/natuzzi-italia/na-living-home-textile",
            "/us/en/shop/natuzzi-italia/na-living-ottomans",
            "/us/en/shop/natuzzi-italia/na-dining-tables",
            "/us/en/shop/natuzzi-italia/na-dining-chairs",
            "/us/en/shop/natuzzi-italia/na-dining-sideboards-storage",
            "/us/en/shop/natuzzi-italia/na-dining-mirrors",
            "/us/en/shop/natuzzi-italia/na-dining-lighting",
            "/us/en/shop/natuzzi-italia/na-dining-home-textile",
            "/us/en/shop/natuzzi-italia/na-bedroom-beds",
            "/us/en/shop/natuzzi-italia/na-bedroom-ottomans-benches",
            "/us/en/shop/natuzzi-italia/na-bedroom-bedside-tables",
            "/us/en/shop/natuzzi-italia/na-bedroom-dressers-chests",
            "/us/en/shop/natuzzi-italia/na-bedroom-desks-storage",
            "/us/en/shop/natuzzi-italia/na-bedroom-lighting",
            "/us/en/shop/natuzzi-italia/na-bedroom-mirrors-clocks",
            "/us/en/shop/natuzzi-italia/na-bedroom-home-textile",
            "/us/en/shop/natuzzi-italia/na-bedroom-valet-armchair",
            "/us/en/shop/natuzzi-italia/na-decor-lighting",
            "/us/en/shop/natuzzi-italia/na-decor-accessories",
            "/us/en/shop/natuzzi-italia/na-decor-home-textile",
            "/us/en/shop/natuzzi-italia/na-decor-scents-candles",
            "/us/en/shop/natuzzi-italia/na-decor-mirrors-clocks",
        ],
    },
    {
        "name": "kerasan",
        "base_url": "https://www.kerasan.com",
        "listing_paths": [
            "/washbasins/",
            "/shower-trays/",
            "/sanitary-ware/",
            "/bathtubs/",
            "/bathroom-accessories/",
            "/taps-bathroom/",
            "/disabled-bathroom/",
            "/bathroom-furniture/",
            "/toiletseat/",
            "/laundry-furniture/",
        ],
    },
]

_config_trace_log = logging.getLogger(__name__)


def log_config_access_snapshot() -> None:
    """
    Trace hook when the scraper reads supplier config: logs method name and high-level args summary.
    On failure, logs the exception and does not re-raise (config is static; logging must not break runs).
    """
    try:
        n = len(SUPPLIER_WEBSITES)
        first_name = SUPPLIER_WEBSITES[0].get("name") if n else None
        _config_trace_log.info(
            "config | method=log_config_access_snapshot | args=() | supplier_entries=%s first_name=%r",
            n,
            first_name,
        )
    except Exception as exc:
        _config_trace_log.exception(
            "config.log_config_access_snapshot caught error | error_type=%s | error=%s",
            type(exc).__name__,
            exc,
        )


# How many listing pages to scrape per supplier (Natuzzi and similar; not used for Tomassini listing count).
LISTING_PAGES_TO_SCRAPE = 2

# Tomassini: max page number is inferred from every ``nav.pagination`` on the listing (top + bottom).
# If > 0, cap pages **per category** when using a hub or multiple paths. 0 = no cap.
TOMASSINI_LISTING_MAX_PAGES_CAP = 0

NATUZZI_DELAY_AFTER_LOAD_SEC = 4.0
NATUZZI_DELAY_BETWEEN_REQUESTS_SEC = 4.0
# Natuzzi / Cloudflare can exceed 60s inside FlareSolverr; HTTP client must stay open longer.
FLARESOLVERR_MAX_TIMEOUT_MS = 120000
FLARESOLVERR_HTTP_TIMEOUT_SEC = 150
CLOUDFLARE_BLOCK_PAGE_MAX_HTML_LEN = 15000

NATUZZI_URL_PATH_SHOP = "/shop/"
NATUZZI_URL_PATH_SHOP_BRAND = "/shop/natuzzi-italia/"
NATUZZI_PATH_SEGMENT_SHOP = "shop"
NATUZZI_PATH_SEGMENT_BRAND = "natuzzi-italia"
NATUZZI_PATH_SLUG_PREFIX = "na-"
NATUZZI_PRODUCT_URL_MIN_SEGMENTS_AFTER_SHOP = 3

NATUZZI_SKIP_TITLE_PHRASES = (
    "vedi tutti",
    "contattaci",
    "rivestimenti",
    "coverings",
    "scopri",
    "scarica",
    "richiedi",
)
NATUZZI_NAME_SELECTORS = (
    "h1",
    "#pdp-sticky-bar h2",
    "main h2",
    "h2.sc-gCEojh",
    "[data-testid='product-name']",
    "[data-testid='product-title']",
    ".product-title",
    "#pdp-presets h3.sc-inrCKc",
    "h3.sc-inrCKc",
)
NATUZZI_NAME_MAX_LEN = 120
NATUZZI_NAME_H2_FALLBACK_MAX_LEN = 80

NATUZZI_DESCRIPTION_SELECTORS = (
    "[data-testid='product-description']",
    ".product-description",
    "section[class*='description']",
    "div[class*='description'] p",
    "main p",
)
NATUZZI_DESCRIPTION_MIN_LEN = 20
NATUZZI_DESCRIPTION_FALLBACK_MIN_BODY_LEN = 50
NATUZZI_DESCRIPTION_FALLBACK_MAX_LEN = 2000
NATUZZI_DESCRIPTION_SELECTOR_TOP_N = 3

NATUZZI_DATA_SCRIPT_MARKERS = ("window.__DATA__", "__DATA__")
NATUZZI_JSON_PRODUCTS_KEY = "products"
NATUZZI_JSON_DIMENSIONS_KEY = "dimensions"
NATUZZI_JSON_CHILDREN_KEY = "children"
NATUZZI_JSON_SCHEMATICS_KEY = "schematics"
NATUZZI_JSON_PRESETS_KEY = "presets"
NATUZZI_JSON_DIMENSION_KEY = "dimension"
NATUZZI_DIMENSION_KEYS = ("L", "A", "P", "width", "height", "depth")
NATUZZI_DIMENSION_JOIN_CM = " cm "
NATUZZI_DIMENSION_JOIN_X = " x "
NATUZZI_DIMENSION_SUFFIX_CM = " cm"

NATUZZI_LD_JSON_SCRIPT_SELECTOR = 'script[type="application/ld+json"]'
NATUZZI_LD_JSON_TYPE_KEY = "@type"
NATUZZI_LD_JSON_TYPE_PRODUCT = "Product"
NATUZZI_LD_JSON_DIMENSION_KEYS = ("depth", "width", "height", "dimensions")
NATUZZI_LD_JSON_WDH_KEYS = ("width", "depth", "height")

NATUZZI_DIMENSION_PRESET_SELECTORS = (
    "#pdp-presets h3.sc-wArth",
    ".sc-wArth.furFKk",
)
NATUZZI_DIMENSION_PRESETS_CONTAINER = "#pdp-presets"
NATUZZI_DIMENSION_REGEX_PRESET = (
    r"cm\s+[LAP]\s+(\d+[/\d]*)\s*x\s+[LAP]\s+(\d+[/\d]*)\s*x\s+[LAP]\s+(\d+[/\d]*)",
    r"(\d+[/\d]*\s*[x×]\s*\d+[/\d]*\s*[x×]\s*\d+[/\d]*\s*cm)",
    r"(\d+[,.]?\d*\s*cm\s*[x×]\s*\d+[,.]?\d*\s*cm\s*[x×]\s*\d+[,.]?\d*\s*cm)",
)
NATUZZI_DIMENSION_REGEX_BODY = (
    r"dimensioni?:\s*([^\n<]+)",
    r"dimensions?:\s*([^\n<]+)",
    r"misure?:\s*([^\n<]+)",
    r"cm\.\s*(\d+[,.]?\d*\s*x\s*\d+[,.]?\d*(?:\s*x\s*\d+[,.]?\d*)?)",
    r"(\d+\s*[x×]\s*\d+\s*[x×]\s*\d+\s*cm)",
    r"(\d+[,.]?\d*\s*cm\s*[x×]\s*\d+[,.]?\d*\s*cm\s*[x×]\s*\d+[,.]?\d*\s*cm)",
    r"cm\s+[LWD]\s+(\d+)\s+x\s+[LWD]\s+(\d+)\s+x\s+[LWD]\s+(\d+)",
    r"cm\s+[LAP]\s+(\d+[/\d]*)\s+x\s+[LAP]\s+(\d+[/\d]*)\s+x\s+[LAP]\s+(\d+[/\d]*)",
)
NATUZZI_DIMENSION_MIN_STR_LEN = 5

NATUZZI_PRICE_SELECTORS = (
    "[data-testid='price']",
    ".listing-price.inline.price",
    ".dhfeCk",
    ".product-price",
    "[class*='price']",
    "[class*='Price']",
)
NATUZZI_PRICE_REGEX = (
    r"[\d.,]+\s*€|€\s*[\d.,]+|eur|prezzo|"
    r"\$[\d,]+(?:\.\d{2})?|[\d,]+\s*\$|usd"
)
NATUZZI_PRICE_EMPTY_REGEX = r"^[0€\s.,]*$"
NATUZZI_PRICE_ON_REQUEST_REGEX = r"prezzo su richiesta|price on request|configure|configura"
NATUZZI_PRICE_ON_REQUEST_LABEL = "Price on request"

NATUZZI_IMAGE_SELECTORS = (
    "main img",
    "#pdp-presets img",
    "img.wpJpM",
    "[data-testid='product-gallery'] img",
    "[class*='gallery'] img",
    "[class*='carousel'] img",
    "article img",
)
NATUZZI_IMAGE_ATTRS = ("src", "data-src", "data-srcset")

NATUZZI_SKU_SELECTORS = (
    'input[name="sku"]',
    '[data-testid="sku"]',
    '[data-product-id]',
    'meta[property="product:id"]',
)
NATUZZI_SKU_ATTRS = ("value", "content", "data-product-id")

# Natuzzi listing: "Load more" (Selenium) and /p/N pagination (FlareSolverr or extra driver pages)
NATUZZI_LOAD_MORE_XPATH = "//button[.//span[normalize-space()='Load more']]"
NATUZZI_LOAD_MORE_MAX_CLICKS = 80
NATUZZI_LOAD_MORE_PAUSE_SEC = 2.0
NATUZZI_LISTING_MAX_PAGINATION_PAGES = 40  # max extra /p/N URLs to fetch after the listing root
NATUZZI_LANDING_MAX_CATEGORY_LINKS = 0  # 0 = no cap when using landing discovery
NATUZZI_LISTING_PATHS_MAX = 0  # 0 = use all entries in listing_paths
