"""
Fetches raw HTML from URLs. Uses requests now; Selenium can be swapped in later.
"""

import logging
from urllib.parse import urljoin

import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_HEADERS = {
    "User-Agent": "BotSkeleton/1.0 (scraper; contact for issues)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en",
}


def get_html(url: str, base_url: str | None = None) -> str:
    """
    Fetch URL and return response text. Uses absolute URL if base_url given and url is relative.
    Raises on connection/timeout errors; caller handles and logs.
    """
    absolute_url = urljoin(base_url or "", url) if base_url else url
    logger.info("Fetching url=%s", absolute_url)
    response = requests.get(
        absolute_url,
        headers=DEFAULT_HEADERS,
        timeout=DEFAULT_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.text
