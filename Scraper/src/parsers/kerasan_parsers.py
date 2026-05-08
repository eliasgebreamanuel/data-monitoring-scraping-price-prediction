import logging
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from src.product_model import Product

logger = logging.getLogger(__name__)

def parse_listing_items(html: str, base_url: str) -> list[str]:
    """
    Extracts links. Kerasan has two types of listing pages:
    1. Sub-category hubs (contains .single-blog)
    2. Product listings (contains .single-product)
    """
    soup = BeautifulSoup(html, "html.parser")
    links = []

    # Check for products first
    product_divs = soup.select(".single-product .product-img a")
    if product_divs:
        for a in product_divs:
            links.append(urljoin(base_url, a.get("href")))
        return links

    # If no products, check for sub-category blocks
    blog_divs = soup.select(".single-blog .blog-photo a")
    for a in blog_divs:
        links.append(urljoin(base_url, a.get("href")))
    
    return links

def parse_detail_page(html: str, url: str, category: str = "", sub_category: str = "") -> Product:
    """Parses the specific product page."""
    soup = BeautifulSoup(html, "html.parser")
    
    # 1. SKU and Name
    # Based on your HTML: <h1> is the code (7429), <h4> is the name (Flo)
    sku = soup.select_one(".product-info h1")
    sku = sku.get_text(strip=True) if sku else ""
    
    name_tag = soup.select_one(".product-info h4.post-title")
    name = name_tag.get_text(strip=True) if name_tag else ""

    # 2. Description
    # Usually located in the div with padding-top: 50px or .product-description
    desc_parts = []
    desc_section = soup.find("div", style=lambda x: x and "padding-top:50px" in x)
    if desc_section:
        desc_parts.append(desc_section.get_text(separator=" ", strip=True))
    
    description = " ".join(desc_parts).strip()

    # 3. Images
    img_tag = soup.select_one("img#imgPrinc")
    images = []
    if img_tag and img_tag.get("src"):
        images.append(urljoin("https://www.kerasan.com", img_tag.get("src")))

    dimension = ""
    
    unit_price = ""

    return Product(
        name=name,
        description=description,
        dimension=dimension,
        unit_price=unit_price,
        material_images=images,
        material_url=url,
        sku=sku,
        category=category,
        sub_category=sub_category
    )