import logging
import time
from urllib.parse import urljoin

import config
from src.bot_skeleton import BotSkeleton
from src.fetcher import get_html  # Assuming you have a fetcher utility
from src.parsers.kerasan_parsers import parse_listing_items, parse_detail_page
from src.product_model import Product

logger = logging.getLogger(__name__)

class KerasanBot(BotSkeleton):
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.kerasan.com"
        self.delay = 1.5

    def execute(self) -> list[Product]:
        # 1. Get Kerasan Config
        site_config = next((s for s in config.SUPPLIER_WEBSITES if s["name"] == "kerasan"), None)
        if not site_config:
            logger.error("Kerasan config not found!")
            return []

        all_products = []
        product_urls_seen = set()

        # 2. Iterate through main categories
        for path in site_config["listing_paths"]:
            cat_url = urljoin(self.base_url, path)
            logger.info(f"Processing Category: {cat_url}")
            
            try:
                html = get_html(cat_url)
                time.sleep(self.delay)
                
                # Listing items could be sub-categories OR direct products
                first_level_links = parse_listing_items(html, self.base_url)
                
                for link in first_level_links:
                    # Check if this is a product page or another listing
                    # Kerasan products usually have "/products/" in the URL
                    if "/products/" in link:
                        if link not in product_urls_seen:
                            product_urls_seen.add(link)
                            p = self._scrape_product(link, category=path.strip("/"))
                            if p: all_products.append(p)
                    else:
                        # It's a sub-category (like /bathtubs/acrylic-bathtubs/)
                        sub_html = get_html(link)
                        time.sleep(self.delay)
                        product_links = parse_listing_items(sub_html, self.base_url)
                        
                        for p_link in product_links:
                            if p_link not in product_urls_seen:
                                product_urls_seen.add(p_link)
                                p = self._scrape_product(
                                    p_link, 
                                    category=path.strip("/"), 
                                    sub_category=link.split("/")[-2]
                                )
                                if p: all_products.append(p)

            except Exception as e:
                logger.error(f"Error processing {cat_url}: {e}")

        logger.info(f"Kerasan Scrape Finished. Found {len(all_products)} products.")
        return all_products

    def _scrape_product(self, url, category="", sub_category=""):
        try:
            logger.info(f"Scraping Product: {url}")
            html = get_html(url)
            time.sleep(self.delay)
            product = parse_detail_page(html, url, category, sub_category)
            return product if product.is_complete() else None
        except Exception as e:
            logger.error(f"Failed to scrape product {url}: {e}")
            return None