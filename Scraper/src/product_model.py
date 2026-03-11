"""
Product data model for scraped materials.
All required fields must be non-empty for a product to be exported.
"""

from dataclasses import dataclass


@dataclass
class Product:
    """Single product with required fields for export."""

    name: str
    description: str
    dimension: str
    unit_price: str
    material_images: list[str]  # one or more image URLs
    material_url: str
    sku: str
    category: str
    sub_category: str

    def is_complete(self) -> bool:
        """True if every required field is non-empty (after strip)."""
        return (
            bool(self.name.strip())
            and bool(self.description.strip())
            and bool(self.dimension.strip())
            and bool(self.unit_price.strip())
            and len(self.material_images) > 0
            and all(u.strip() for u in self.material_images)
            and bool(self.material_url.strip())
            and bool(self.sku.strip())
        )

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
        }
