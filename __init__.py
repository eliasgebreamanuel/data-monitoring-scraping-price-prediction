"""ILS Wave 1 MVP: BIM track, Coohom track, Scraping ecosystem, consolidation report."""

__all__ = ["BIM", "Coohom", "Scraper", "consolidation"]

# Relative imports only when this file is loaded as a package __init__; pytest can import it
# without a parent (e.g. during test collection), where relative imports would fail.
if __package__:
    from . import BIM
    from . import Coohom
    from . import Scraper
    from . import consolidation
