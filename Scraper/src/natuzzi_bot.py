# """Natuzzi scraper. Uses FlareSolverr (optional) or undetected-chromedriver/Selenium."""

# import logging
# import os
# import re
# import time
# from urllib.parse import urljoin, urlparse

# import config
# from src.bot_skeleton import BotSkeleton
# from src.parsers.natuzzi_parsers import (
#     listing_page_has_load_more_button,
#     parse_detail_page,
#     parse_landing_page,
#     parse_listing_page,
#     parse_listing_pagination_urls,
# )
# from src.product_model import Product

# logger = logging.getLogger(__name__)


# def _is_cloudflare_block_page(html: str) -> bool:
#     """True if HTML is the Cloudflare block page."""
#     max_len = getattr(config, "CLOUDFLARE_BLOCK_PAGE_MAX_HTML_LEN", 15000)
#     lower = html.lower()
#     return (
#         "sorry, you have been blocked" in lower
#         or ("attention required" in lower and "cloudflare" in lower and len(html) < max_len)
#         or ("you are unable to access" in lower and "natuzzi" in lower and len(html) < max_len)
#     )


# def _get_natuzzi_config() -> dict:
#     """Natuzzi supplier entry from config."""
#     for site in config.SUPPLIER_WEBSITES:
#         if site.get("name") == "natuzzi_editions":
#             return site
#     raise ValueError("Natuzzi supplier 'natuzzi_editions' not found in config.SUPPLIER_WEBSITES")


# def _listing_urls_from_landing(site: dict, get_html) -> list[str]:
#     """Fetch landing page and return category/listing URLs. On failure returns []."""
#     landing_path = site.get("landing_path")
#     if not landing_path:
#         return []
#     base = site["base_url"]
#     url = urljoin(base, landing_path)
#     try:
#         html = get_html(url)
#         if _is_cloudflare_block_page(html):
#             return []
#         items = parse_landing_page(html, base)
#         urls = [item["url"] for item in items if item.get("url")]
#         cap = int(getattr(config, "NATUZZI_LANDING_MAX_CATEGORY_LINKS", 0) or 0)
#         if cap > 0:
#             urls = urls[:cap]
#         return urls
#     except Exception as e:
#         logger.warning("Landing page fetch failed, using config listing_paths: %s", e)
#         return []


# def _listing_urls(site: dict, get_html=None) -> list[str]:
#     """
#     Build listing URLs: non-empty ``listing_paths`` first (Tomassini-style), else landing,
#     else ``listing_path`` + legacy ``?page=`` indices.
#     """
#     base = site["base_url"]
#     paths = site.get("listing_paths") or []
#     if paths:
#         raw = [urljoin(base, str(p).strip()) for p in paths if str(p).strip()]
#         cap = int(getattr(config, "NATUZZI_LISTING_PATHS_MAX", 0) or 0)
#         if cap > 0:
#             raw = raw[:cap]
#         if raw:
#             return raw
#     if site.get("landing_path") and get_html:
#         from_listing = _listing_urls_from_landing(site, get_html)
#         if from_listing:
#             return from_listing
#     path = (site.get("listing_path") or "").strip()
#     if not path:
#         return []
#     first = urljoin(base, path)
#     urls = [first]
#     for page in range(2, config.LISTING_PAGES_TO_SCRAPE + 1):
#         sep = "&" if "?" in first else "?"
#         urls.append(f"{first}{sep}page={page}")
#     return urls


# def _canonical_listing_root(url: str, base_url: str) -> str:
#     """Strip ``/p/N`` from a Natuzzi listing URL."""
#     u = url.split("#")[0].strip()
#     p = urlparse(u)
#     path = re.sub(r"/p/\d+$", "", (p.path or "").rstrip("/"), flags=re.I) or "/"
#     if not path.startswith("/"):
#         path = "/" + path.lstrip("/")
#     if p.netloc:
#         return f"{p.scheme}://{p.netloc}{path}"
#     return urljoin(base_url, path)


# def _expand_listing_via_load_more(driver) -> None:
#     """Click ``Load more`` until it disappears or click budget is exhausted (Selenium only)."""
#     from selenium.webdriver.common.by import By
#     from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException

#     xpath = getattr(config, "NATUZZI_LOAD_MORE_XPATH", "//button[.//span[normalize-space()='Load more']]")
#     max_clicks = int(getattr(config, "NATUZZI_LOAD_MORE_MAX_CLICKS", 80))
#     pause = float(getattr(config, "NATUZZI_LOAD_MORE_PAUSE_SEC", 2.0))
#     for _ in range(max_clicks):
#         try:
#             btn = driver.find_element(By.XPATH, xpath)
#         except NoSuchElementException:
#             break
#         try:
#             if not btn.is_displayed():
#                 break
#         except StaleElementReferenceException:
#             continue
#         try:
#             driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
#         except Exception:
#             pass
#         time.sleep(0.4)
#         try:
#             btn.click()
#         except StaleElementReferenceException:
#             continue
#         except Exception as exc:
#             logger.debug("Load more click stopped: %s", exc)
#             break
#         time.sleep(pause)


# def _gather_listing_product_urls(
#     listing_url: str,
#     base_url: str,
#     get_html,
#     driver,
#     delay_after_load: float,
#     delay_between: float,
# ) -> list[str]:
#     """
#     Collect product URLs for one category.

#     With **Selenium** (``driver`` set): opens each listing URL, clicks **Load more** until it
#     disappears, then parses; also follows ``/p/N`` pagination.

#     With **FlareSolverr** (``driver`` is None): only static HTML per URL plus ``/p/N`` pages.
#     FlareSolverr cannot click **Load more**; a warning is logged when that button is still present.
#     """
#     root = _canonical_listing_root(listing_url, base_url)
#     max_extra = int(getattr(config, "NATUZZI_LISTING_MAX_PAGINATION_PAGES", 40) or 40)
#     seen: set[str] = set()
#     ordered: list[str] = []

#     def merge(html: str) -> bool:
#         if _is_cloudflare_block_page(html):
#             return False
#         for item in parse_listing_page(html, base_url):
#             u = (item.get("url") or "").strip()
#             if u and u not in seen:
#                 seen.add(u)
#                 ordered.append(u)
#         return True

#     def page_urls_from(html: str, page_root: str) -> list[str]:
#         pages = parse_listing_pagination_urls(html, page_root, base_url)
#         if len(pages) <= 1:
#             return pages
#         return [pages[0]] + pages[1 : 1 + max_extra]

#     if driver is not None:
#         driver.get(root)
#         time.sleep(delay_after_load)
#         _expand_listing_via_load_more(driver)
#         html0 = driver.page_source
#         if not merge(html0):
#             logger.warning("Listing page blocked (Cloudflare): %s", root)
#             return ordered
#         for page_url in page_urls_from(html0, root)[1:]:
#             driver.get(page_url)
#             time.sleep(delay_after_load)
#             _expand_listing_via_load_more(driver)
#             h = driver.page_source
#             if not merge(h):
#                 logger.warning("Listing page blocked (Cloudflare): %s", page_url)
#                 break
#             time.sleep(delay_between)
#     else:
#         html0 = get_html(root)
#         if not merge(html0):
#             logger.warning("Listing page blocked (Cloudflare): %s", root)
#             return ordered
#         if listing_page_has_load_more_button(html0):
#             logger.warning(
#                 "Listing %s still shows «Load more» in HTML; FlareSolverr cannot click it, so only "
#                 "the first paint (plus any /p/N pages below) is collected. Unset FLARESOLVERR_URL to use "
#                 "Chrome/Selenium, which expands Load more automatically.",
#                 root,
#             )
#         for page_url in page_urls_from(html0, root)[1:]:
#             html = get_html(page_url)
#             if not merge(html):
#                 logger.warning("Listing page blocked (Cloudflare): %s", page_url)
#                 break
#             if listing_page_has_load_more_button(html):
#                 logger.warning(
#                     "Listing %s still shows «Load more»; FlareSolverr cannot expand it.", page_url
#                 )
#     return ordered


# def _flaresolverr_health_ok(flaresolverr_url: str) -> bool:
#     """GET FlareSolverr root (e.g. http://host:8191/) — fast; avoids a full Natuzzi solve just for startup."""
#     try:
#         import urllib.request
#         from urllib.parse import urlparse, urlunparse

#         p = urlparse(flaresolverr_url)
#         root = urlunparse((p.scheme, p.netloc, "/", "", "", ""))
#         with urllib.request.urlopen(root, timeout=10) as resp:
#             body = resp.read().lower()
#         return b"flaresolverr" in body or b"ready" in body
#     except Exception as exc:
#         logger.warning("FlareSolverr health check failed: %s", exc)
#         return False


# def _flaresolverr_timeouts() -> tuple[int, int]:
#     """(maxTimeout ms for FlareSolverr browser, urllib client timeout seconds). Override via env vars."""
#     max_timeout_ms = int(
#         os.environ.get(
#             "FLARESOLVERR_MAX_TIMEOUT_MS",
#             str(getattr(config, "FLARESOLVERR_MAX_TIMEOUT_MS", 120000)),
#         )
#     )
#     http_timeout_sec = int(
#         os.environ.get(
#             "FLARESOLVERR_HTTP_TIMEOUT_SEC",
#             str(getattr(config, "FLARESOLVERR_HTTP_TIMEOUT_SEC", 150)),
#         )
#     )
#     return max_timeout_ms, http_timeout_sec


# def _flaresolverr_post_json(flaresolverr_url: str, payload: dict, http_timeout_sec: int) -> dict | None:
#     """POST JSON to FlareSolverr ``/v1``."""
#     import json
#     import urllib.request

#     try:
#         body = json.dumps(payload).encode("utf-8")
#         req = urllib.request.Request(
#             flaresolverr_url,
#             data=body,
#             headers={"Content-Type": "application/json"},
#             method="POST",
#         )
#         with urllib.request.urlopen(req, timeout=http_timeout_sec) as resp:
#             return json.loads(resp.read().decode())
#     except Exception as e:
#         logger.warning("FlareSolverr POST failed: %s", e)
#         return None


# def _flaresolverr_session_create(flaresolverr_url: str) -> str | None:
#     """One shared browser session (faster than spawning Chrome per URL)."""
#     _, ht = _flaresolverr_timeouts()
#     create_timeout = min(max(ht, 90), 180)
#     data = _flaresolverr_post_json(flaresolverr_url, {"cmd": "sessions.create"}, create_timeout)
#     if not data or data.get("status") != "ok":
#         logger.warning("FlareSolverr sessions.create failed: %s", data)
#         return None
#     sid = data.get("session")
#     sol = data.get("solution")
#     if isinstance(sol, dict):
#         sid = sid or sol.get("session")
#     return sid if isinstance(sid, str) and sid.strip() else None


# def _flaresolverr_session_destroy(flaresolverr_url: str, session_id: str) -> None:
#     if not session_id:
#         return
#     data = _flaresolverr_post_json(
#         flaresolverr_url,
#         {"cmd": "sessions.destroy", "session": session_id},
#         60,
#     )
#     if data and data.get("status") == "ok":
#         logger.info("FlareSolverr session closed")
#     else:
#         logger.debug("FlareSolverr sessions.destroy response: %s", data)


# def _fetch_via_flaresolverr(url: str, flaresolverr_url: str, session: str | None = None) -> str | None:
#     """Fetch URL via FlareSolverr ``request.get``. Returns HTML or None."""
#     max_timeout_ms, http_timeout_sec = _flaresolverr_timeouts()
#     payload: dict = {"cmd": "request.get", "url": url, "maxTimeout": max_timeout_ms}
#     if session:
#         payload["session"] = session
#     data = _flaresolverr_post_json(flaresolverr_url, payload, http_timeout_sec)
#     if not data:
#         return None
#     if data.get("status") == "ok" and "solution" in data:
#         sol = data["solution"]
#         return sol.get("response") or sol.get("html") or ""
#     logger.warning("FlareSolverr returned status=%s", data.get("status"))
#     return None


# def _create_driver(headed: bool = False):
#     """Create browser driver: undetected-chromedriver if available, else Selenium Chrome/Chromium."""
#     version_main = os.environ.get("UC_VERSION_MAIN")
#     try:
#         import undetected_chromedriver as uc
#         kwargs = {"headless": not headed}
#         if version_main:
#             try:
#                 kwargs["version_main"] = int(version_main)
#             except ValueError:
#                 pass
#         driver = uc.Chrome(**kwargs)
#         logger.info("Using undetected-chromedriver")
#         return driver
#     except ImportError:
#         logger.warning("undetected-chromedriver not installed; falling back to Selenium Chrome")
#     except Exception as e:
#         logger.warning("undetected-chromedriver failed (%s); falling back to Selenium", str(e)[:60])

#     # 2) Selenium Chrome/Chromium fallback
#     try:
#         from selenium import webdriver
#         from selenium.webdriver.chrome.options import Options as ChromeOptions
#     except ImportError:
#         logger.error("Selenium not installed. pip install selenium")
#         return None

#     args = [
#         "--no-sandbox",
#         "--disable-dev-shm-usage",
#         "--disable-gpu",
#         "--disable-blink-features=AutomationControlled",
#         "--window-size=1920,1080",
#     ]
#     if not headed:
#         args.append("--headless=new")
#     opts = ChromeOptions()
#     opts.add_experimental_option("excludeSwitches", ["enable-automation"])
#     opts.add_argument(
#         "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
#     )
#     for a in args:
#         opts.add_argument(a)
#     try:
#         return webdriver.Chrome(options=opts)
#     except Exception as e:
#         logger.warning("Chrome failed (%s), trying Chromium...", str(e)[:60])

#     for binary in ("/usr/bin/chromium-browser", "/usr/bin/chromium", "/snap/bin/chromium"):
#         try:
#             opts = ChromeOptions()
#             opts.binary_location = binary
#             opts.add_experimental_option("excludeSwitches", ["enable-automation"])
#             for a in args:
#                 opts.add_argument(a)
#             return webdriver.Chrome(options=opts)
#         except Exception:
#             continue
#     return None


# class NatuzziBot(BotSkeleton):
#     """Scrapes Natuzzi using undetected-chromedriver or FlareSolverr, then BeautifulSoup."""

#     def __init__(self, headed: bool = False) -> None:
#         super().__init__()
#         self._headed = headed

#     def execute(self) -> list[Product]:
#         site = _get_natuzzi_config()
#         supplier_key = site["name"]
#         base_url = site["base_url"]
#         flaresolverr_url = os.environ.get("FLARESOLVERR_URL", "").strip()

#         delay_after_load = getattr(config, "NATUZZI_DELAY_AFTER_LOAD_SEC", 4.0)
#         delay_between = getattr(config, "NATUZZI_DELAY_BETWEEN_REQUESTS_SEC", 4.0)

#         flare_session: str | None = None
#         if flaresolverr_url:
#             logger.info("Using FlareSolverr at %s", flaresolverr_url)
#             driver = None
#             if not _flaresolverr_health_ok(flaresolverr_url):
#                 logger.error(
#                     "FlareSolverr at %s is not reachable (wrong URL or service not running). "
#                     "Example: docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest  "
#                     "then FLARESOLVERR_URL=http://127.0.0.1:8191/v1",
#                     flaresolverr_url,
#                 )
#                 return []
#             flare_session = _flaresolverr_session_create(flaresolverr_url)
#             if flare_session:
#                 logger.info("FlareSolverr browser session active (reuse across requests)")
#             else:
#                 logger.warning("FlareSolverr sessions.create failed; each request may start a new browser (slower)")
#         else:
#             driver = _create_driver(headed=self._headed)
#             if driver is None:
#                 logger.error(
#                     "No browser driver. Install Chrome/Chromium and from the Scraper/ folder run: "
#                     "pip install -r requirements.txt  (selenium; optional: undetected-chromedriver). "
#                     "Or set FLARESOLVERR_URL to a running FlareSolverr."
#                 )
#                 return []

#         def get_html(url: str) -> str:
#             if flaresolverr_url:
#                 html = _fetch_via_flaresolverr(url, flaresolverr_url, flare_session)
#                 if html:
#                     time.sleep(delay_between)
#                     return html
#                 return ""
#             driver.get(url)
#             time.sleep(delay_after_load)
#             return driver.page_source

#         products: list[Product] = []
#         try:
#             listing_urls = _listing_urls(site, get_html)
#             product_seen: set[str] = set()
#             product_urls: list[str] = []
#             for url in listing_urls:
#                 try:
#                     batch = _gather_listing_product_urls(
#                         url,
#                         base_url,
#                         get_html,
#                         driver,
#                         delay_after_load,
#                         delay_between,
#                     )
#                     for u in batch:
#                         if u not in product_seen:
#                             product_seen.add(u)
#                             product_urls.append(u)
#                     logger.info("Listing %s: %d product URLs (running total %d)", url, len(batch), len(product_urls))
#                 except Exception as e:
#                     logger.warning("Skip listing %s: %s", url, e)
#                 time.sleep(delay_between)

#             for url in product_urls:
#                 try:
#                     html = get_html(url)
#                     time.sleep(delay_between)
#                     if _is_cloudflare_block_page(html):
#                         logger.warning("Product page blocked (Cloudflare): %s", url)
#                         continue
#                     product = parse_detail_page(html, url)
#                     if product and product.is_complete():
#                         products.append(product)
#                 except Exception as e:
#                     logger.warning("Skip product %s: %s", url, e)

#             logger.info("Natuzzi scrape finished: %d complete products from %s", len(products), supplier_key)
#             return products
#         finally:
#             if flaresolverr_url and flare_session:
#                 _flaresolverr_session_destroy(flaresolverr_url, flare_session)
#             if driver:
#                 try:
#                     driver.quit()
#                 except Exception:
#                     pass


# """Natuzzi scraper. Uses FlareSolverr (optional) or undetected-chromedriver/Selenium."""

import logging
import os
import re
import time
import csv
from urllib.parse import urljoin, urlparse

import config
from src.bot_skeleton import BotSkeleton
from src.parsers.natuzzi_parsers import (
    listing_page_has_load_more_button,
    parse_detail_page,
    parse_landing_page,
    parse_listing_page,
    parse_listing_pagination_urls,
)
from src.product_model import Product

logger = logging.getLogger(__name__)

# --- HELPER FUNCTIONS ---

def _is_cloudflare_block_page(html: str) -> bool:
    """True if HTML is the Cloudflare block page."""
    max_len = getattr(config, "CLOUDFLARE_BLOCK_PAGE_MAX_HTML_LEN", 15000)
    lower = (html or "").lower()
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
        urls = [item["url"] for item in items if item.get("url")]
        cap = int(getattr(config, "NATUZZI_LANDING_MAX_CATEGORY_LINKS", 0) or 0)
        if cap > 0:
            urls = urls[:cap]
        return urls
    except Exception as e:
        logger.warning("Landing page fetch failed: %s", e)
        return []

def _listing_urls(site: dict, get_html=None) -> list[str]:
    base = site["base_url"]
    paths = site.get("listing_paths") or []
    if paths:
        raw = [urljoin(base, str(p).strip()) for p in paths if str(p).strip()]
        if raw: return raw
    if site.get("landing_path") and get_html:
        from_listing = _listing_urls_from_landing(site, get_html)
        if from_listing: return from_listing
    path = (site.get("listing_path") or "").strip()
    if not path: return []
    first = urljoin(base, path)
    urls = [first]
    for page in range(2, config.LISTING_PAGES_TO_SCRAPE + 1):
        sep = "&" if "?" in first else "?"
        urls.append(f"{first}{sep}page={page}")
    return urls

def _canonical_listing_root(url: str, base_url: str) -> str:
    u = url.split("#")[0].strip()
    p = urlparse(u)
    path = re.sub(r"/p/\d+$", "", (p.path or "").rstrip("/"), flags=re.I) or "/"
    if not path.startswith("/"): path = "/" + path.lstrip("/")
    return urljoin(base_url, path) if not p.netloc else f"{p.scheme}://{p.netloc}{path}"

def _expand_listing_via_load_more(driver) -> None:
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
    xpath = getattr(config, "NATUZZI_LOAD_MORE_XPATH", "//button[.//span[normalize-space()='Load more']]")
    max_clicks = int(getattr(config, "NATUZZI_LOAD_MORE_MAX_CLICKS", 80))
    pause = float(getattr(config, "NATUZZI_LOAD_MORE_PAUSE_SEC", 2.0))
    for _ in range(max_clicks):
        try:
            btn = driver.find_element(By.XPATH, xpath)
            if not btn.is_displayed(): break
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
            time.sleep(0.4)
            btn.click()
            time.sleep(pause)
        except (NoSuchElementException, StaleElementReferenceException): break
        except Exception: break

def _gather_listing_product_urls(listing_url, base_url, get_html, driver, delay_after_load, delay_between) -> list[str]:
    root = _canonical_listing_root(listing_url, base_url)
    max_extra = int(getattr(config, "NATUZZI_LISTING_MAX_PAGINATION_PAGES", 40) or 40)
    seen: set[str] = set()
    ordered: list[str] = []

    def merge(html: str) -> bool:
        if _is_cloudflare_block_page(html): return False
        for item in parse_listing_page(html, base_url):
            u = (item.get("url") or "").strip()
            if u and u not in seen:
                seen.add(u)
                ordered.append(u)
        return True

    if driver is not None:
        driver.get(root)
        time.sleep(delay_after_load)
        _expand_listing_via_load_more(driver)
        html0 = driver.page_source
        merge(html0)
    else:
        html0 = get_html(root)
        if merge(html0) and listing_page_has_load_more_button(html0):
            logger.warning("Listing %s still has 'Load More'. FlareSolverr cannot expand it.", root)
    
    return ordered

# --- FLARESOLVERR FUNCTIONS ---

def _flaresolverr_health_ok(flaresolverr_url: str) -> bool:
    try:
        import urllib.request
        p = urlparse(flaresolverr_url)
        root = f"{p.scheme}://{p.netloc}/"
        with urllib.request.urlopen(root, timeout=10) as resp:
            return b"flaresolverr" in resp.read().lower()
    except: return False

def _flaresolverr_timeouts():
    return 120000, 150

def _flaresolverr_post_json(url, payload, timeout):
    import json
    import urllib.request
    try:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        logger.warning("FlareSolverr POST failed: %s", e)
        return None

def _flaresolverr_session_create(flaresolverr_url):
    data = _flaresolverr_post_json(flaresolverr_url, {"cmd": "sessions.create"}, 90)
    if data and data.get("status") == "ok":
        return data.get("session") or data.get("solution", {}).get("session")
    return None

def _flaresolverr_session_destroy(flaresolverr_url, session_id):
    if session_id:
        _flaresolverr_post_json(flaresolverr_url, {"cmd": "sessions.destroy", "session": session_id}, 60)

def _fetch_via_flaresolverr(url, flaresolverr_url, session=None):
    ms, ht = _flaresolverr_timeouts()
    payload = {"cmd": "request.get", "url": url, "maxTimeout": ms}
    if session: payload["session"] = session
    data = _flaresolverr_post_json(flaresolverr_url, payload, ht)
    if data and data.get("status") == "ok":
        sol = data.get("solution", {})
        return sol.get("response") or sol.get("html") or ""
    return None

# --- DRIVER FUNCTIONS ---

def _create_driver(headed=False):
    try:
        import undetected_chromedriver as uc
        return uc.Chrome(headless=not headed)
    except:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        opts = Options()
        if not headed: opts.add_argument("--headless=new")
        return webdriver.Chrome(options=opts)

# --- BOT CLASS ---

class NatuzziBot(BotSkeleton):
    def __init__(self, headed: bool = False) -> None:
        super().__init__()
        self._headed = headed

    def save_to_csv(self, products: list[Product]):
        """Saves scraped data to CSV immediately."""
        if not products:
            logger.warning("No products found to export.")
            return
        
        filename = "natuzzi_products_export.csv"
        # Extract headers from the first product
        fieldnames = ["name", "description", "dimension", "unit_price", "material_images", "material_url", "sku", "category", "sub_category"]
        
        try:
            with open(filename, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for p in products:
                    writer.writerow(p.to_row())
            logger.info(">>> SUCCESS: Exported %d products to %s", len(products), filename)
        except Exception as e:
            logger.error("Failed to write CSV: %s", e)

    def execute(self) -> list[Product]:
        site = _get_natuzzi_config()
        base_url = site["base_url"]
        flaresolverr_url = os.environ.get("FLARESOLVERR_URL", "").strip()
        
        delay_after_load = getattr(config, "NATUZZI_DELAY_AFTER_LOAD_SEC", 4.0)
        delay_between = getattr(config, "NATUZZI_DELAY_BETWEEN_REQUESTS_SEC", 4.0)

        flare_session = None
        driver = None
        
        if flaresolverr_url:
            logger.info("Using FlareSolverr at %s", flaresolverr_url)
            flare_session = _flaresolverr_session_create(flaresolverr_url)
        else:
            logger.info("Using Browser Driver (No FlareSolverr)")
            driver = _create_driver(headed=self._headed)

        def get_html(url: str) -> str:
            if flaresolverr_url:
                html = _fetch_via_flaresolverr(url, flaresolverr_url, flare_session)
                time.sleep(delay_between)
                return html or ""
            driver.get(url)
            time.sleep(delay_after_load)
            return driver.page_source

        products: list[Product] = []
        try:
            # 1. URL GATHERING
            listing_urls = _listing_urls(site, get_html)
            product_urls = []
            seen_urls = set()

            logger.info("Gathering product links from %d categories...", len(listing_urls))
            for url in listing_urls:
                try:
                    batch = _gather_listing_product_urls(url, base_url, get_html, driver, delay_after_load, delay_between)
                    for u in batch:
                        if u not in seen_urls:
                            seen_urls.add(u)
                            product_urls.append(u)
                except Exception as e:
                    logger.warning("Skipping listing %s: %s", url, e)

            # 2. DETAIL SCRAPING
            total = len(product_urls)
            logger.info("Total products to scrape: %d", total)

            for i, url in enumerate(product_urls, 1):
                # PROGRESS LOGGING
                logger.info("[%d/%d] Scraping product: %s", i, total, url)
                
                try:
                    html = get_html(url)
                    if not html or _is_cloudflare_block_page(html):
                        logger.warning("Blocked or empty page at: %s", url)
                        continue
                    
                    product = parse_detail_page(html, url)
                    if product and product.is_complete():
                        products.append(product)
                        # Log success every 5 products to show it's alive
                        if len(products) % 5 == 0:
                            logger.info("Current count: %d complete products found.", len(products))
                    
                except Exception as e:
                    logger.error("Error on product %s: %s", url, e)
                
                time.sleep(delay_between)

            # 3. CSV EXPORT
            self.save_to_csv(products)
            return products

        finally:
            if flaresolverr_url and flare_session:
                _flaresolverr_session_destroy(flaresolverr_url, flare_session)
            if driver:
                try: driver.quit()
                except: pass