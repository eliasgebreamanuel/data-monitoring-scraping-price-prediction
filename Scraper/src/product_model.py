"""
Product data model for scraped materials.
Export requires a product URL and at least a name or SKU; dimension, price, description,
and images may be empty strings / empty list and still export.
"""

import logging
from dataclasses import dataclass

from src.scraper_method_trace import trace_calls

_log = logging.getLogger(__name__)


@dataclass
class Product:
    """Single product with required fields for export."""

    name: str
    description: str
    dimension: str
    unit_price: str
    material_images: list[str]
    material_url: str
    sku: str
    category: str
    sub_category: str
    manufacturer: str
    designer: str

    @trace_calls(_log, entry_level=logging.DEBUG)
    def is_complete(self) -> bool:
        """True if the row is worth exporting: URL plus name or SKU. Optional fields may be empty."""
        url_ok = bool((self.material_url or "").strip())
        id_ok = bool((self.name or "").strip()) or bool((self.sku or "").strip())
        return url_ok and id_ok

    @trace_calls(_log, entry_level=logging.DEBUG)
    def to_row(self) -> dict[str, str]:
        """For CSV export: same keys as field names. material_images joined by ', ' (field is quoted by CSV so commas don't split columns)."""
        return {
            "name": self.name,
            "description": self.description,
            "dimension": self.dimension,
            "unit_price": self.unit_price,
            "material_images": ", ".join(self.material_images),
            "material_url": self.material_url,
            "sku": self.sku,
            "category": self.category,
            "sub_category": self.sub_category,
             "manufacturer": self.manufacturer,
            "designer": self.designer
        }
