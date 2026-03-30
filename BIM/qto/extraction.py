"""Geometric quantity extraction: linear, area, volume, count."""

from __future__ import annotations

from ..config import Config as cfg
from ..utility.logger import get_logger
from ..utility.getters import BIMGetters

BASE_QUANTITY_KEYS = cfg.QTO_BASE_QUANTITY_KEYS
logger = get_logger(__name__)


def _validate_and_normalize_input(elements_list: list[dict] | None) -> tuple[list[dict], bool]:
    """Validate and normalize input list. Return (normalized_list, is_valid)."""
    if elements_list is None:
        logger.debug("Input elements_list is None; using empty list.")
        return [], True

    if not isinstance(elements_list, list):
        logger.warning("Expected list of elements, got '%s'. Returning empty report.", type(elements_list).__name__)
        return [], False

    return elements_list, True


def _filter_element_list(elements_list: list[dict]) -> tuple[list[dict], int, int]:
    """
    Filter elements by type validity and skip rules.
    Return (filtered_list, skipped_invalid_count, skipped_type_count).
    """
    skip_types = {"IfcGrid"}
    filtered: list[dict] = []
    skipped_invalid = 0
    skipped_by_type = 0

    for element in elements_list:
        if not isinstance(element, dict):
            skipped_invalid += 1
            continue
        if element.get("IFC Type") in skip_types:
            skipped_by_type += 1
            continue
        filtered.append(element)

    return filtered, skipped_invalid, skipped_by_type


def _accumulate_quantities_by_type(elements: list[dict]) -> tuple[dict[str, dict], int]:
    """
    Group elements by type key and accumulate their quantities.
    Return (grouped_dict, processing_error_count).
    """
    by_type: dict[str, dict] = {}
    skipped_processing_errors = 0

    for element in elements:
        try:
            key = BIMGetters.get_element_type_key(element)
            if key not in by_type:
                by_type[key] = {
                    "type": key,
                    "ifc_type": element.get("IFC Type"),
                    "count": 0,
                    **{q_key: 0.0 for q_key in BASE_QUANTITY_KEYS},
                }

            row = by_type[key]
            row["count"] += 1
            quantities = BIMGetters.extract_base_quantities(element, BASE_QUANTITY_KEYS)
            for q_key in BASE_QUANTITY_KEYS:
                row[q_key] += quantities[q_key]
        except Exception as error:
            skipped_processing_errors += 1
            logger.exception("Failed to process QTO element: %s", error)

    return by_type, skipped_processing_errors


def _calculate_totals_from_rows(report_rows: list[dict]) -> dict:
    """Calculate aggregated totals from report rows."""
    return {
        "count": sum(r["count"] for r in report_rows),
        "NetVolume": sum(r["NetVolume"] for r in report_rows),
        "GrossVolume": sum(r["GrossVolume"] for r in report_rows),
        "GrossSideArea": sum(r["GrossSideArea"] for r in report_rows),
        "NetSideArea": sum(r["NetSideArea"] for r in report_rows),
        "GrossArea": sum(r["GrossArea"] for r in report_rows),
        "NetArea": sum(r["NetArea"] for r in report_rows),
        "Area": sum(r["Area"] for r in report_rows),
        "Length": sum(r["Length"] for r in report_rows),
    }


"""
Build grouped QTO rows and totals from extracted IFC elements.
"""

def build_qto_report(elements_list: list[dict] | None = None) -> tuple[list[dict], dict]:
    # Validate and normalize input
    elements_list, input_valid = _validate_and_normalize_input(elements_list)

    # Filter elements by type and validity
    filtered, skipped_invalid, skipped_by_type = _filter_element_list(elements_list)

    # Accumulate quantities by type key
    by_type, skipped_processing_errors = _accumulate_quantities_by_type(filtered)

    # Sort rows and calculate totals
    report_rows = sorted(by_type.values(), key=lambda r: (str(r["ifc_type"]), str(r["type"])))
    totals = _calculate_totals_from_rows(report_rows)

    # Log summary if there were any skips
    if skipped_invalid or skipped_by_type or skipped_processing_errors:
        logger.info(
            "QTO extraction completed with skips. invalid=%d skipped_types=%d processing_errors=%d",
            skipped_invalid,
            skipped_by_type,
            skipped_processing_errors,
        )

    return report_rows, totals

"""
Extract lengths grouped by QTO type.
"""
def extract_linear_metrics(elements):
    try:
        rows, _ = build_qto_report(elements)
        return [{"type": row["type"], "ifc_type": row["ifc_type"], "Length": row["Length"]} for row in rows]
    except Exception as error:
        logger.exception("Failed to extract linear metrics: %s", error)
        raise

"""
Extract area metrics grouped by QTO type.
"""
def extract_surface_areas(elements):
    try:
        rows, _ = build_qto_report(elements)
        return [
            {
                "type": row["type"],
                "ifc_type": row["ifc_type"],
                "GrossSideArea": row["GrossSideArea"],
                "GrossArea": row["GrossArea"],
                "NetArea": row["NetArea"],
                "Area": row["Area"],
            }
            for row in rows
        ]
    except Exception as error:
        logger.exception("Failed to extract surface areas: %s", error)
        raise

"""
Extract volume metrics grouped by QTO type.
"""
def extract_volumetric_data(elements):
    try:
        rows, _ = build_qto_report(elements)
        return [
            {
                "type": row["type"],
                "ifc_type": row["ifc_type"],
                "NetVolume": row["NetVolume"],
                "GrossVolume": row["GrossVolume"],
            }
            for row in rows
        ]
    except Exception as error:
        logger.exception("Failed to extract volumetric data: %s", error)
        raise

"""
Return grouped and total element counts."
"""
def extract_count(elements):
    try:
        rows, totals = build_qto_report(elements)
        return {
            "rows": [{"type": row["type"], "ifc_type": row["ifc_type"], "count": row["count"]} for row in rows],
            "total_count": totals["count"],
        }
    except Exception as error:
        logger.exception("Failed to extract count metrics: %s", error)
        raise
