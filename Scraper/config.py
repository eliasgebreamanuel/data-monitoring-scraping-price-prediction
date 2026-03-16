"""
Supplier and scraper configuration.
URLs and site list live here; no hardcoded values in bot code.
"""

# Each entry: name (slug for output), base_url, listing_path.
# Natuzzi: listing_paths = two categories (2 pages); site uses Cloudflare, bot uses undetected-chromedriver.
SUPPLIER_WEBSITES = [
    {
        "name": "tomassini_wardrobes",
        "base_url": "https://www.tomassini.com",
        "listing_path": "/en/wardrobes",
    },
    {
        "name": "natuzzi_editions",
        "base_url": "https://www.natuzzi.com",
        "landing_path": "/it/it/natuzzi-italia",
        "listing_path": "/it/it/shop/natuzzi-italia/na-living-divani",
        "listing_paths": [
            "/it/it/shop/natuzzi-italia/na-living-divani",
            "/it/it/shop/natuzzi-italia/na-dining-tavoli",
        ],
    },
]

# How many listing pages to scrape per supplier
LISTING_PAGES_TO_SCRAPE = 2

NATUZZI_DELAY_AFTER_LOAD_SEC = 4.0
NATUZZI_DELAY_BETWEEN_REQUESTS_SEC = 4.0
FLARESOLVERR_MAX_TIMEOUT_MS = 60000
FLARESOLVERR_HTTP_TIMEOUT_SEC = 65
CLOUDFLARE_BLOCK_PAGE_MAX_HTML_LEN = 15000

# --- Natuzzi parser (no hardcoded literals in natuzzi_parsers.py) ---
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
NATUZZI_PRICE_REGEX = r"[\d.,]+\s*€|€\s*[\d.,]+|eur|prezzo"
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
