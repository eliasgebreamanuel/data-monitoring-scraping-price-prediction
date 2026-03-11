"""
Supplier and scraper configuration.
URLs and site list live here; no hardcoded values in bot code.
"""

# Each entry: name (slug for output), base_url, listing_path.
SUPPLIER_WEBSITES = [
    {
        "name": "tomassini_wardrobes",
        "base_url": "https://www.tomassini.com",
        "listing_path": "/en/wardrobes",
    },
]

# How many listing pages to scrape per supplier
LISTING_PAGES_TO_SCRAPE = 2
