from io import BytesIO
from datetime import datetime
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import Config as cfg
from ..utility.logger import get_logger
from .report import Report

logger = get_logger(__name__)


class QTOReport(Report):
    """Generate a styled QTO PDF report from extracted BIM elements."""

    def __init__(self, context: dict | None = None):
        self.context = dict(context or {})
        self.styles = getSampleStyleSheet()
        self.font_name = self._register_primary_font()

        self.styles["BodyText"].fontName = self.font_name
        self.styles["Heading2"].fontName = self.font_name

    def _register_primary_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning("QTO font registration failed, using fallback: %s", error)
            return cfg.QA_FONT_FALLBACK_NAME

    def _draw_header(self, canvas, doc):
        page_width, page_height = A4

        canvas.setFillColor(cfg.QA_PAGE_BACKGROUND_COLOR)
        canvas.rect(0, 0, page_width, page_height, stroke=0, fill=1)

        top_margin = cfg.QA_HEADER_TOP_MARGIN
        banner_height = cfg.QA_HEADER_BANNER_HEIGHT
        banner_y = page_height - top_margin - banner_height

        canvas.setFillColor(cfg.QA_HEADER_BANNER_COLOR)
        canvas.rect(0, banner_y, page_width, banner_height, stroke=0, fill=1)

        if getattr(cfg, "QA_LOGO_PATH", None):
            try:
                logo_h = cfg.QA_HEADER_LOGO_HEIGHT
                logo_w = cfg.QA_HEADER_LOGO_WIDTH
                logo_x = cfg.QA_HEADER_LOGO_X
                logo_y = page_height - top_margin - logo_h + cfg.QA_HEADER_LOGO_Y_OFFSET
                canvas.drawImage(
                    cfg.QA_LOGO_PATH,
                    logo_x,
                    logo_y,
                    width=logo_w,
                    height=logo_h,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception as error:
                logger.warning("Failed to draw QTO logo: %s", error)

        canvas.setFillColor(cfg.QA_HEADER_TEXT_COLOR)
        canvas.setFont(self.font_name, 14)
        canvas.drawString(30, banner_y + banner_height - 20, "Quantity Takeoff Report")

        canvas.setFont(self.font_name, 10)
        labels_y = banner_y + 16
        canvas.drawString(30, labels_y, f"Project: {self.context.get('project', '')}")
        canvas.drawString(300, labels_y, f"Version: {self.context.get('version', '')}")
        canvas.drawString(400, labels_y, f"Phase: {self.context.get('phase', '')}")
        canvas.drawRightString(
            page_width - 30,
            labels_y,
            datetime.now().strftime("%Y-%m-%d"),
        )

    def _build_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> Table:
        table = Table([headers] + rows, repeatRows=1, colWidths=col_widths)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), cfg.QA_COLOR_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), cfg.QA_COLOR_BLACK),
                    ("GRID", (0, 0), (-1, -1), 0.5, cfg.QA_COLOR_GRID),
                    ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [cfg.QA_COLOR_WHITE, cfg.QA_COLOR_ALT_ROW]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        return table

    def _to_float(self, value, default: float = 0.0) -> float:
        try:
            if value is None:
                return default
            return float(value)
        except (TypeError, ValueError):
            return default

    def _quantity(self, element: dict, key: str, default: float = 0.0) -> float:
        props = element.get("Properties") or {}
        bq = props.get("BaseQuantities") or {}
        return self._to_float(bq.get(key), default)

    def _property(self, element: dict, pset_key: str, prop_key: str, default: float = 0.0) -> float:
        props = element.get("Properties") or {}
        pset = props.get(pset_key) or {}
        return self._to_float(pset.get(prop_key), default)

    def _is_external(self, element: dict, pset_key: str) -> bool:
        props = element.get("Properties") or {}
        pset = props.get(pset_key) or {}
        value = pset.get("IsExternal")

        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes"}
        return False

    def _type_label(self, element: dict) -> str:
        props = element.get("Properties") or {}
        qto = props.get("Pset_QuantityTakeOff")
        if isinstance(qto, dict) and qto.get("Reference"):
            return str(qto["Reference"])
        return str(element.get("IFC Type", "Unknown"))

    def _masonry_bucket(self, element: dict) -> str:
        """Classify masonry element into internal/external with reference-based priority."""
        label = self._type_label(element).lower()
        name = str(element.get("Name", "")).lower()

        # Prefer explicit type tokens in reference/name when available.
        if "ar_int" in label or "_int_" in label or "interior" in label:
            return "internal"
        if "ar_int" in name or "_int_" in name or "interior" in name:
            return "internal"

        if "ar_ext" in label or "_ext_" in label or "exterior" in label:
            return "external"
        if "ar_ext" in name or "_ext_" in name or "exterior" in name:
            return "external"

        return "external" if self._is_external(element, "Pset_WallCommon") else "internal"

    def _parse_width_depth_from_name(self, element_name: str) -> tuple[str, str]:
        match = re.search(r"(\d+)\s*[xX]\s*(\d+)", element_name or "")
        if not match:
            return "-", "-"
        return f"{match.group(1)}", f"{match.group(2)}"

    def _collect_class_elements(self, data: list) -> dict[str, list[dict]]:
        grouped = {
            "IfcWallStandardCase": [],
            "IfcSlab": [],
            "IfcColumn": [],
            "IfcRailing": [],
            "IfcBeam": [],
        }

        for element in data or []:
            if not isinstance(element, dict):
                continue
            ifc_type = str(element.get("IFC Type", ""))
            if ifc_type in grouped:
                grouped[ifc_type].append(element)

        return grouped

    def _aggregate_column_rows(self, columns: list[dict]) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in columns:
            type_label = self._type_label(element)
            name = str(element.get("Name", ""))
            width, depth = self._parse_width_depth_from_name(name)

            if type_label not in grouped:
                grouped[type_label] = {
                    "width": width,
                    "depth": depth,
                    "count": 0,
                    "net_volume": 0.0,
                }

            grouped[type_label]["count"] += 1
            grouped[type_label]["net_volume"] += self._quantity(element, "NetVolume", 0.0)

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            count = item["count"]
            net_volume_value = item["net_volume"]
            total_net_volume = net_volume_value * count
            rows.append(
                [
                    f"1.1.{index}",
                    type_label,
                    str(count),
                    item["width"],
                    item["depth"],
                    f"{net_volume_value:.2f}",
                    f"{total_net_volume:.2f}",
                ]
            )
        return rows

    def _aggregate_slab_rows(self, slabs: list[dict]) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in slabs:
            type_label = self._type_label(element)
            if type_label not in grouped:
                grouped[type_label] = {
                    "thickness": self._quantity(element, "Width", 0.0),
                    "count": 0,
                    "net_area": 0.0,
                    "net_volume": 0.0,
                }

            grouped[type_label]["count"] += 1
            grouped[type_label]["net_area"] += self._quantity(element, "NetArea", 0.0)
            grouped[type_label]["net_volume"] += self._quantity(element, "NetVolume", 0.0)

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            count = item["count"]
            net_volume_value = item["net_volume"]
            total_net_volume = net_volume_value * count
            rows.append(
                [
                    f"1.2.{index}",
                    type_label,
                    str(count),
                    f"{item['thickness']:.2f}",
                    f"{item['net_area']:.2f}",
                    f"{net_volume_value:.2f}",
                    f"{total_net_volume:.2f}",
                ]
            )
        return rows

    def _aggregate_masonry_rows(
        self, walls: list[dict], item_prefix: str, start_index: int = 1
    ) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in walls:
            type_label = self._type_label(element)
            if type_label not in grouped:
                grouped[type_label] = {
                    "thickness": self._quantity(element, "Width", 0.0),
                    "count": 0,
                    "net_area": 0.0,
                }

            grouped[type_label]["count"] += 1
            side_area = self._quantity(element, "NetSideArea", 0.0)
            area = self._quantity(element, "NetArea", 0.0)
            grouped[type_label]["net_area"] += side_area if side_area > 0 else area

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=start_index):
            item = grouped[type_label]
            rows.append(
                [
                    f"{item_prefix}.{index}",
                    type_label,
                    str(item["count"]),
                    f"{item['thickness']:.2f}",
                    f"{item['net_area']:.2f}",
                ]
            )
        return rows

    def _aggregate_railing_rows(self, railings: list[dict], item_prefix: str) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in railings:
            type_label = self._type_label(element)
            if type_label not in grouped:
                grouped[type_label] = {
                    "height": self._property(element, "Pset_RailingCommon", "Height", 0.0),
                    "count": 0,
                    "length": 0.0,
                }

            grouped[type_label]["count"] += 1
            grouped[type_label]["length"] += self._quantity(element, "Length", 0.0)

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            rows.append(
                [
                    f"{item_prefix}.{index}",
                    type_label,
                    str(item["count"]),
                    f"{item['height']:.2f}",
                    f"{item['length']:.2f}",
                ]
            )
        return rows

    def _empty_row(self, size: int) -> list[list[str]]:
        row = ["-"] * size
        return [row]

    def _append_concrete_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        elements.append(Paragraph("1. Concrete works", self.styles["Heading2"]))
        elements.append(Spacer(1, 6))
        elements.append(
            Paragraph(
                "This section includes reinforced concrete structural elements extracted from the model.",
                self.styles["BodyText"],
            )
        )
        elements.append(Spacer(1, 8))

        elements.append(Paragraph("1.1 Column", self.styles["Heading2"]))
        elements.append(Spacer(1, 6))
        column_rows = self._aggregate_column_rows(grouped_classes.get("IfcColumn", []))
        elements.append(
            self._build_table(
                [
                    "Item No",
                    "Type",
                    "Count",
                    "Width (mm)",
                    "Depth (mm)",
                    "Net volume (m3)",
                    "Total Net Volume (m3)",
                ],
                column_rows if column_rows else self._empty_row(7),
                [50, 120, 45, 60, 60, 100, 110],
            )
        )
        elements.append(Spacer(1, 10))

        elements.append(Paragraph("1.2 Slab", self.styles["Heading2"]))
        elements.append(Spacer(1, 6))
        slab_rows = self._aggregate_slab_rows(grouped_classes.get("IfcSlab", []))
        elements.append(
            self._build_table(
                ["Item No","Type","Count", "Thickness(cm)", "Net Area(m2)", "Net Volume(m3)", "Total Net Volume(m3)"],
                slab_rows if slab_rows else self._empty_row(7),
                [50, 120, 45, 60, 60, 100, 110],
            )
        )
        elements.append(Spacer(1, 12))

    def _append_masonry_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        elements.append(Paragraph("2. Masonry works", self.styles["Heading2"]))
        elements.append(Spacer(1, 6))
        elements.append(
            Paragraph(
                "This section includes masonry wall elements extracted from the model.",
                self.styles["BodyText"],
            )
        )
        elements.append(Spacer(1, 8))

        walls = grouped_classes.get("IfcWallStandardCase", [])
        external_walls = [w for w in walls if self._masonry_bucket(w) == "external"]
        internal_walls = [w for w in walls if self._masonry_bucket(w) == "internal"]

        elements.append(Paragraph("2.1 External", self.styles["Heading2"]))
        elements.append(Spacer(1, 4))
        masonry_external_rows = self._aggregate_masonry_rows(external_walls, "2.1", start_index=1)
        elements.append(
            self._build_table(
                ["Item No", "Type", "Count", "Thickness(cm)", "Net Area(m2)"],
                masonry_external_rows if masonry_external_rows else self._empty_row(5),
                [55, 175, 45, 70, 100],
            )
        )
        elements.append(Spacer(1, 8))

        elements.append(Paragraph("2.2 Internal", self.styles["Heading2"]))
        elements.append(Spacer(1, 4))
        masonry_internal_rows = self._aggregate_masonry_rows(
            internal_walls,
            "2.1",
            start_index=(len(masonry_external_rows) + 1),
        )
        elements.append(
            self._build_table(
                ["Item No", "Type", "Count", "Thickness(cm)", "Net Area(m2)"],
                masonry_internal_rows if masonry_internal_rows else self._empty_row(5),
                [55, 175, 45, 70, 100],
            )
        )
        elements.append(Spacer(1, 12))

    def _append_railing_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        elements.append(Paragraph("3. Railing works", self.styles["Heading2"]))
        elements.append(Spacer(1, 6))
        elements.append(
            Paragraph(
                "This section includes Railing elements extracted from the model.",
                self.styles["BodyText"],
            )
        )
        elements.append(Spacer(1, 8))

        elements.append(Paragraph("3.1 Glass railing", self.styles["Heading2"]))
        elements.append(Spacer(1, 4))
        railing_rows = self._aggregate_railing_rows(grouped_classes.get("IfcRailing", []), "3.1")
        elements.append(
            self._build_table(
                ["Item No", "Type", "Count", "Height", "Length"],
                railing_rows if railing_rows else self._empty_row(5),
                [55, 195, 45, 75, 90],
            )
        )

    def generate_pdf_report(self, data: list) -> bytes:
        grouped_classes = self._collect_class_elements(data)
        elements = []
        self._append_concrete_section(elements, grouped_classes)
        self._append_masonry_section(elements, grouped_classes)
        self._append_railing_section(elements, grouped_classes)

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=cfg.QA_REPORT_LEFT_MARGIN,
            rightMargin=cfg.QA_REPORT_RIGHT_MARGIN,
            topMargin=cfg.QA_REPORT_TOP_MARGIN,
            bottomMargin=cfg.QA_REPORT_BOTTOM_MARGIN,
        )

        doc.build(elements, onFirstPage=self._draw_header, onLaterPages=self._draw_header)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
