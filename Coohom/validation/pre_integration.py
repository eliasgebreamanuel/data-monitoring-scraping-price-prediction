"""Pre-integration validation: every Coohom element validated against the database."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def run_pre_integration_validation(interior_assets, db_connection):
    """Validate every Coohom element against the shared PostgreSQL material catalog."""
    logger.warning("run_pre_integration_validation is not implemented")
    raise NotImplementedError("run_pre_integration_validation is not implemented")
