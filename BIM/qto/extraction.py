"""Geometric quantity extraction: linear, area, volume, count."""

from __future__ import annotations


BASE_QUANTITY_KEYS = (
    "NetVolume",
    "GrossVolume",
    "GrossSideArea",
    "NetSideArea",
    "GrossFootprintArea",
    "GrossArea",
    "NetArea",
    "Area",
    "Length",
    "CrossSectionArea",
    "OuterSurfaceArea",
    "Perimeter",
)

"""
Extract numeric BaseQuantities and return 0 for missing values.
"""
def _get_base_quantities(element: dict) -> dict:
    props = element.get("Properties") or {}
    bq = props.get("BaseQuantities") or {}
    return {key: (bq.get(key, 0) or 0) for key in BASE_QUANTITY_KEYS}

"""
Group by QTO reference first, otherwise by IFC type.
"""

def get_type_key(element: dict) -> str:
    props = element.get("Properties") or {}
    qto = props.get("Pset_QuantityTakeOff")
    if isinstance(qto, dict):
        ref = qto.get("Reference")
        if ref:
            return str(ref)
    return str(element.get("IFC Type", "Unknown"))

"""
Build grouped QTO rows and totals from extracted IFC elements.
"""

def build_qto_report(elements_list: list[dict] | None = None) -> tuple[list[dict], dict]:
    elements_list = elements_list or []

    skip_types = {"IfcGrid"}
    filtered = [el for el in elements_list if el.get("IFC Type") not in skip_types]

    by_type: dict[str, dict] = {}
    for element in filtered:
        key = get_type_key(element)
        if key not in by_type:
            by_type[key] = {
                "type": key,
                "ifc_type": element.get("IFC Type"),
                "count": 0,
                **{q_key: 0 for q_key in BASE_QUANTITY_KEYS},
            }

        row = by_type[key]
        row["count"] += 1
        quantities = _get_base_quantities(element)
        for q_key in BASE_QUANTITY_KEYS:
            row[q_key] += quantities[q_key]

    report_rows = sorted(by_type.values(), key=lambda r: (str(r["ifc_type"]), str(r["type"])))
    totals = {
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
    return report_rows, totals

"""
Extract lengths grouped by QTO type.
"""
def extract_linear_metrics(elements):
    rows, _ = build_qto_report(elements)
    return [{"type": row["type"], "ifc_type": row["ifc_type"], "Length": row["Length"]} for row in rows]

"""
Extract area metrics grouped by QTO type.
"""
def extract_surface_areas(elements):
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

"""
Extract volume metrics grouped by QTO type.
"""
def extract_volumetric_data(elements):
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

"""
Return grouped and total element counts."
"""
def extract_count(elements):
    rows, totals = build_qto_report(elements)
    return {
        "rows": [{"type": row["type"], "ifc_type": row["ifc_type"], "count": row["count"]} for row in rows],
        "total_count": totals["count"],
    }
