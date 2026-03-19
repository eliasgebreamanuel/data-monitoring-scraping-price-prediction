"""Natuzzi scraper. Uses FlareSolverr (optional) or undetected-chromedriver/Selenium."""

import logging
import os
import time
from urllib.parse import urljoin

import config
from src.bot_skeleton import BotSkeleton
from src.parsers.natuzzi_parsers import parse_detail_page, parse_landing_page, parse_listing_page
from src.product_model import Product

logger = logging.getLogger(__name__)


def _is_cloudflare_block_page(html: str) -> bool:
    """True if HTML is the Cloudflare block page."""
    max_len = getattr(config, "CLOUDFLARE_BLOCK_PAGE_MAX_HTML_LEN", 15000)
    lower = html.lower()
    return (
        "sorry, you have been blocked" in lower
        or ("attention required" in lower and "cloudflare" in lower and len(html) < max_len)
        or ("you are unable to access" in lower and "natuzzi" in lower and len(html) < max_len)
    )


def _get_natuzzi_config() -> dict:
    """Natuzzi supplier entry from config."""
    for site in config.SUPPLIER_WEBSITES:
        if site.get("name") == "natuzzi_editions":
            return site
    raise ValueError("Natuzzi supplier 'natuzzi_editions' not found in config.SUPPLIER_WEBSITES")


def _listing_urls_from_landing(site: dict, get_html) -> list[str]:
    """Fetch landing page and return category/listing URLs. On failure returns []."""
    landing_path = site.get("landing_path")
    if not landing_path:
        return []
    base = site["base_url"]
    url = urljoin(base, landing_path)
    try:
        html = get_html(url)
        if _is_cloudflare_block_page(html):
            return []
        items = parse_landing_page(html, base)
        return [item["url"] for item in items if item.get("url")][:20]
    except Exception as e:
        logger.warning("Landing page fetch failed, using config listing_paths: %s", e)
        return []


def _listing_urls(site: dict, get_html=None) -> list[str]:
    """Build listing URLs: from landing if available, else listing_paths, else listing_path + page param."""
    base = site["base_url"]
    if site.get("landing_path") and get_html:
        from_listing = _listing_urls_from_landing(site, get_html)
        if from_listing:
            return from_listing
    if site.get("listing_paths"):
        return [urljoin(base, p) for p in site["listing_paths"][: config.LISTING_PAGES_TO_SCRAPE * 2]]
    path = site["listing_path"]
    first = urljoin(base, path)
    urls = [first]
    for page in range(2, config.LISTING_PAGES_TO_SCRAPE + 1):
        sep = "&" if "?" in first else "?"
        urls.append(f"{first}{sep}page={page}")
    return urls


def _fetch_via_flaresolverr(url: str, flaresolverr_url: str) -> str | None:
    """Fetch URL via FlareSolverr. Returns HTML or None."""
    try:
        import json
        import urllib.request

        max_timeout_ms = getattr(config, "FLARESOLVERR_MAX_TIMEOUT_MS", 60000)
        http_timeout_sec = getattr(config, "FLARESOLVERR_HTTP_TIMEOUT_SEC", 65)
        body = json.dumps({"cmd": "request.get", "url": url, "maxTimeout": max_timeout_ms}).encode("utf-8")
        req = urllib.request.Request(
            flaresolverr_url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=http_timeout_sec) as resp:
            data = json.loads(resp.read().decode())
        if data.get("status") == "ok" and "solution" in data:
            sol = data["solution"]
            return sol.get("response") or sol.get("html") or ""
        logger.warning("FlareSolverr returned status=%s", data.get("status"))
        return None
    except Exception as e:
        logger.warning("FlareSolverr fetch failed: %s", e)
        return None


def _create_driver(headed: bool = False):
    """Create browser driver: undetected-chromedriver if available, else Selenium Chrome/Chromium."""
    version_main = os.environ.get("UC_VERSION_MAIN")
    try:
        import undetected_chromedriver as uc
        kwargs = {"headless": not headed}
        if version_main:
            try:
                kwargs["version_main"] = int(version_main)
            except ValueError:
                pass
        driver = uc.Chrome(**kwargs)
        logger.info("Using undetected-chromedriver")
        return driver
    except ImportError:
        logger.warning("undetected-chromedriver not installed; falling back to Selenium Chrome")
    except Exception as e:
        logger.warning("undetected-chromedriver failed (%s); falling back to Selenium", str(e)[:60])

    # 2) Selenium Chrome/Chromium fallback
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options as ChromeOptions
    except ImportError:
        logger.error("Selenium not installed. pip install selenium")
        return None

    args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-blink-features=AutomationControlled",
        "--window-size=1920,1080",
    ]
    if not headed:
        args.append("--headless=new")
    opts = ChromeOptions()
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_argument(
        "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    for a in args:
        opts.add_argument(a)
    try:
        return webdriver.Chrome(options=opts)
    except Exception as e:
        logger.warning("Chrome failed (%s), trying Chromium...", str(e)[:60])

    for binary in ("/usr/bin/chromium-browser", "/usr/bin/chromium", "/snap/bin/chromium"):
        try:
            opts = ChromeOptions()
            opts.binary_location = binary
            opts.add_experimental_option("excludeSwitches", ["enable-automation"])
            for a in args:
                opts.add_argument(a)
            return webdriver.Chrome(options=opts)
        except Exception:
            continue
    return None


class NatuzziBot(BotSkeleton):
    """Scrapes Natuzzi using undetected-chromedriver or FlareSolverr, then BeautifulSoup."""

    def __init__(self, headed: bool = False) -> None:
        super().__init__()
        self._headed = headed

    def execute(self) -> list[Product]:
        site = _get_natuzzi_config()
        supplier_key = site["name"]
        base_url = site["base_url"]
        flaresolverr_url = os.environ.get("FLARESOLVERR_URL", "").strip()

        delay_after_load = getattr(config, "NATUZZI_DELAY_AFTER_LOAD_SEC", 4.0)
        delay_between = getattr(config, "NATUZZI_DELAY_BETWEEN_REQUESTS_SEC", 4.0)

        def get_html(url: str) -> str:
            if flaresolverr_url:
                html = _fetch_via_flaresolverr(url, flaresolverr_url)
                if html:
                    time.sleep(delay_between)
                    return html
                return ""
            driver.get(url)
            time.sleep(delay_after_load)
            return driver.page_source

        if flaresolverr_url:
            logger.info("Using FlareSolverr at %s", flaresolverr_url)
            driver = None
        else:
            driver = _create_driver(headed=self._headed)
            if driver is None:
                return []

        listing_urls = _listing_urls(site, get_html)
        product_urls: list[str] = []
        try:
            for url in listing_urls:
                try:
                    html = get_html(url)
                    time.sleep(delay_between)
                    if _is_cloudflare_block_page(html):
                        logger.warning("Listing page blocked (Cloudflare): %s", url)
                        continue
                    items = parse_listing_page(html, base_url)
                    for item in items:
                        u = item.get("url")
                        if u and u not in product_urls:
                            product_urls.append(u)
                except Exception as e:
                    logger.warning("Skip listing %s: %s", url, e)
        finally:
            pass

        products: list[Product] = []
        for url in product_urls:
            try:
                html = get_html(url)
                time.sleep(delay_between)
                if _is_cloudflare_block_page(html):
                    logger.warning("Product page blocked (Cloudflare): %s", url)
                    continue
                product = parse_detail_page(html, url)
                if product and product.is_complete():
                    products.append(product)
            except Exception as e:
                logger.warning("Skip product %s: %s", url, e)

        if driver:
            driver.quit()
        logger.info("Natuzzi scrape finished: %d complete products from %s", len(products), supplier_key)
        return products
