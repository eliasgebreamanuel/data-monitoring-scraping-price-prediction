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
        try:
            self.styles = getSampleStyleSheet()
        except Exception as error:
            logger.exception("Failed to initialize sample styles for QTO report: %s", error)
            raise
        self.font_name = self._register_primary_font()

        try:
            self.styles[cfg.QA_STYLE_BODY_TEXT].fontName = self.font_name
            self.styles[cfg.QA_STYLE_HEADING_2].fontName = self.font_name
        except KeyError as error:
            logger.warning("QTO style key missing while applying fonts: %s", error)
    """ register the primary font for the report. """
    def _register_primary_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning(cfg.QTO_LOG_WARNING_FONT_REGISTRATION, error)
            return cfg.QA_FONT_FALLBACK_NAME
    """ draw the header on each page of the PDF report. """
    def _draw_header(self, canvas, doc):
        try:
            page_width, page_height = A4

            canvas.setFillColor(cfg.QA_PAGE_BACKGROUND_COLOR)
            canvas.rect(0, 0, page_width, page_height, stroke=0, fill=1)

            top_margin = cfg.QA_HEADER_TOP_MARGIN
            banner_height = cfg.QA_HEADER_BANNER_HEIGHT
            banner_y = page_height - top_margin - banner_height

            canvas.setFillColor(cfg.QA_HEADER_BANNER_COLOR)
            canvas.rect(0, banner_y, page_width, banner_height, stroke=0, fill=1)

            if getattr(cfg, cfg.QA_LOGO_PATH_ATTR, None):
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
                    logger.warning(cfg.QTO_LOG_WARNING_LOGO_DRAW, error)

            canvas.setFillColor(cfg.QA_HEADER_TEXT_COLOR)
            canvas.setFont(self.font_name, cfg.QTO_HEADER_TITLE_FONT_SIZE)
            canvas.drawString(
                cfg.QTO_HEADER_TITLE_X,
                banner_y + banner_height - cfg.QTO_HEADER_TITLE_Y_OFFSET,
                cfg.QTO_REPORT_TITLE,
            )

            canvas.setFont(self.font_name, cfg.QTO_HEADER_LABEL_FONT_SIZE)
            labels_y = banner_y + cfg.QTO_HEADER_LABELS_Y_OFFSET
            canvas.drawString(
                cfg.QTO_HEADER_LABEL_PROJECT_X,
                labels_y,
                f"{cfg.QTO_HEADER_LABEL_PROJECT_TEXT}: {self.context.get('project', '')}",
            )
            canvas.drawString(
                cfg.QTO_HEADER_LABEL_VERSION_X,
                labels_y,
                f"{cfg.QTO_HEADER_LABEL_VERSION_TEXT}: {self.context.get('version', '')}",
            )
            canvas.drawString(
                cfg.QTO_HEADER_LABEL_PHASE_X,
                labels_y,
                f"{cfg.QTO_HEADER_LABEL_PHASE_TEXT}: {self.context.get('phase', '')}",
            )
            canvas.drawRightString(
                page_width - cfg.QTO_HEADER_LABEL_DATE_RIGHT_PADDING,
                labels_y,
                datetime.now().strftime(cfg.QTO_DATE_FORMAT),
            )
        except Exception as error:
            logger.exception("Failed to draw QTO report header: %s", error)
            raise
    """ build a styled table for the PDF report with given headers, rows, and column widths. """
    def _build_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> Table:
        try:
            table = Table(
                [headers] + rows,
                repeatRows=cfg.QTO_TABLE_REPEAT_ROWS,
                colWidths=col_widths,
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), cfg.QA_COLOR_GREEN),
                        ("TEXTCOLOR", (0, 0), (-1, 0), cfg.QA_COLOR_BLACK),
                        ("GRID", (0, 0), (-1, -1), cfg.QTO_TABLE_GRID_WIDTH, cfg.QA_COLOR_GRID),
                        ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                        ("FONTSIZE", (0, 0), (-1, -1), cfg.QTO_TABLE_FONT_SIZE),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [cfg.QA_COLOR_WHITE, cfg.QA_COLOR_ALT_ROW]),
                        ("VALIGN", (0, 0), (-1, -1), cfg.QTO_TABLE_VALIGN),
                    ]
                )
            )
            return table
        except Exception as error:
            logger.exception("Failed to build QTO table with headers=%s: %s", headers, error)
            raise
    """ convert a value to float, returning a default if conversion fails. """
    def _to_float(self, value, default: float = 0.0) -> float:
        try:
            if value is None:
                return default
            return float(value)
        except (TypeError, ValueError):
            logger.debug("Failed to convert value to float: %r. Using default=%s", value, default)
            return default

    def _fmt_number(self, value: float) -> str:
        return format(value, f".{cfg.QTO_NUMBER_DECIMALS}f")
    """ extract a quantity value from an element's properties, using a specified key and default. """
    def _quantity(self, element: dict, key: str, default: float = 0.0) -> float:
        if not isinstance(element, dict):
            logger.warning("Invalid element type in _quantity: %s", type(element).__name__)
            return default
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            logger.warning("Invalid properties type in _quantity for key='%s': %s", key, type(props).__name__)
            return default
        bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
        if not isinstance(bq, dict):
            logger.warning("Invalid base quantities type in _quantity for key='%s': %s", key, type(bq).__name__)
            return default
        return self._to_float(bq.get(key), default)
    """ extract a property value from an element's properties, using specified keys and default. """
    def _property(self, element: dict, pset_key: str, prop_key: str, default: float = 0.0) -> float:
        if not isinstance(element, dict):
            logger.warning("Invalid element type in _property: %s", type(element).__name__)
            return default
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            logger.warning("Invalid properties type in _property: %s", type(props).__name__)
            return default
        pset = props.get(pset_key) or {}
        if not isinstance(pset, dict):
            logger.warning("Invalid pset type in _property for pset='%s': %s", pset_key, type(pset).__name__)
            return default
        return self._to_float(pset.get(prop_key), default)

    def _to_meters(self, value: float) -> float:
        return self._to_float(value, 0.0) * cfg.QTO_LENGTH_TO_METER_FACTOR
    
    def _is_external(self, element: dict, pset_key: str) -> bool:
        if not isinstance(element, dict):
            logger.warning("Invalid element type in _is_external: %s", type(element).__name__)
            return False
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            logger.warning("Invalid properties type in _is_external: %s", type(props).__name__)
            return False
        pset = props.get(pset_key) or {}
        if not isinstance(pset, dict):
            logger.warning("Invalid pset type in _is_external for pset='%s': %s", pset_key, type(pset).__name__)
            return False
        value = pset.get(cfg.QTO_KEY_IS_EXTERNAL)

        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.strip().lower() in cfg.QTO_IS_EXTERNAL_TRUE_VALUES
        return False

    def _type_label(self, element: dict) -> str:
        if not isinstance(element, dict):
            logger.warning("Invalid element type in _type_label: %s", type(element).__name__)
            return cfg.QTO_TYPE_UNKNOWN
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            props = {}
        qto = props.get(cfg.QTO_PSET_QTO)
        if isinstance(qto, dict) and qto.get(cfg.QTO_KEY_REFERENCE):
            return str(qto[cfg.QTO_KEY_REFERENCE])
        return str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))

    def _masonry_bucket(self, element: dict) -> str:
        """Classify masonry element into internal/external with reference-based priority."""
        label = self._type_label(element).lower()
        name = str(element.get(cfg.QTO_KEY_NAME, "")).lower()

        # Prefer explicit type tokens in reference/name when available.
        if any(token in label for token in cfg.QTO_MASONRY_INTERNAL_TOKENS):
            return cfg.QTO_BUCKET_INTERNAL
        if any(token in name for token in cfg.QTO_MASONRY_INTERNAL_TOKENS):
            return cfg.QTO_BUCKET_INTERNAL

        if any(token in label for token in cfg.QTO_MASONRY_EXTERNAL_TOKENS):
            return cfg.QTO_BUCKET_EXTERNAL
        if any(token in name for token in cfg.QTO_MASONRY_EXTERNAL_TOKENS):
            return cfg.QTO_BUCKET_EXTERNAL

        return (
            cfg.QTO_BUCKET_EXTERNAL
            if self._is_external(element, cfg.QTO_PSET_WALL_COMMON)
            else cfg.QTO_BUCKET_INTERNAL
        )

    def _parse_width_depth_from_name(self, element_name: str) -> tuple[str, str]:
        match = re.search(cfg.QTO_NAME_DIMENSIONS_REGEX, element_name or "")
        if not match:
            return cfg.QTO_EMPTY_CELL_VALUE, cfg.QTO_EMPTY_CELL_VALUE
        width_m = self._to_float(match.group(1), 0.0) / 1000.0
        depth_m = self._to_float(match.group(2), 0.0) / 1000.0
        return self._fmt_number(width_m), self._fmt_number(depth_m)

    def _parse_slab_thickness_m_from_text(self, text: str) -> float:
        """Extract slab thickness in meters from text patterns such as '200mm', '20cm', or '0.2m'."""
        if not text:
            return 0.0

        mm_match = re.search(r"(\d+(?:\.\d+)?)\s*mm\b", text, flags=re.IGNORECASE)
        if mm_match:
            return self._to_float(mm_match.group(1), 0.0) / 1000.0

        cm_match = re.search(r"(\d+(?:\.\d+)?)\s*cm\b", text, flags=re.IGNORECASE)
        if cm_match:
            return self._to_float(cm_match.group(1), 0.0) / 100.0

        m_match = re.search(r"(\d+(?:\.\d+)?)\s*m\b", text, flags=re.IGNORECASE)
        if m_match:
            return self._to_float(m_match.group(1), 0.0)

        return 0.0

    def _slab_thickness_m(self, element: dict) -> float:
        """
        Compute slab thickness in meters.
        Priority:
        1) Parse explicit thickness from label/name (e.g. Generic 200mm).
        2) Use BaseQuantities Width when available.
        3) Derive from NetVolume / NetArea (meters).
        """
        label_m = self._parse_slab_thickness_m_from_text(self._type_label(element))
        if label_m > 0:
            return label_m

        name_m = self._parse_slab_thickness_m_from_text(str(element.get(cfg.QTO_KEY_NAME, "")))
        if name_m > 0:
            return name_m

        width = self._quantity(element, cfg.QTO_QUANTITY_WIDTH, 0.0)
        if width > 0:
            return width

        net_area = self._quantity(element, cfg.QTO_QUANTITY_NET_AREA, 0.0)
        net_volume = self._quantity(element, cfg.QTO_QUANTITY_NET_VOLUME, 0.0)
        if net_area > 0 and net_volume > 0:
            return net_volume / net_area

        return 0.0

    def _collect_class_elements(self, data: list) -> dict[str, list[dict]]:
        grouped = {
            cfg.QTO_CLASS_WALL_STANDARD: [],
            cfg.QTO_CLASS_SLAB: [],
            cfg.QTO_CLASS_COLUMN: [],
            cfg.QTO_CLASS_RAILING: [],
            cfg.QTO_CLASS_BEAM: [],
        }

        skipped_invalid = 0
        for element in data or []:
            if not isinstance(element, dict):
                skipped_invalid += 1
                continue
            ifc_type = str(element.get(cfg.QTO_KEY_IFC_TYPE, ""))
            if ifc_type in grouped:
                grouped[ifc_type].append(element)

        if skipped_invalid:
            logger.info("Skipped %d invalid QTO elements while grouping classes.", skipped_invalid)

        return grouped

    def _aggregate_column_rows(self, columns: list[dict]) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in columns:
            type_label = self._type_label(element)
            name = str(element.get(cfg.QTO_KEY_NAME, ""))
            width, depth = self._parse_width_depth_from_name(name)

            if type_label not in grouped:
                grouped[type_label] = {
                    "width": width,
                    "depth": depth,
                    "height_m": 0.0,
                    "count": 0,
                    "net_volume": 0.0,
                }

            grouped[type_label]["count"] += 1
            grouped[type_label]["height_m"] = max(
                grouped[type_label]["height_m"],
                self._to_meters(self._quantity(element, cfg.QTO_QUANTITY_LENGTH, 0.0)),
            )
            grouped[type_label]["net_volume"] = self._quantity(element, cfg.QTO_QUANTITY_NET_VOLUME, 0.0)

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            count = item["count"]
            net_volume_value = item["net_volume"]
            total_net_volume = net_volume_value * count
            rows.append(
                [
                    f"{cfg.QTO_ITEM_PREFIX_COLUMN}.{index}",
                    type_label,
                    str(count),
                    item["width"],
                    item["depth"],
                    self._fmt_number(item["height_m"]),
                    self._fmt_number(net_volume_value),
                    self._fmt_number(total_net_volume),
                ]
            )
        return rows

    def _aggregate_slab_rows(self, slabs: list[dict]) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in slabs:
            type_label = self._type_label(element)
            slab_thickness_m = self._slab_thickness_m(element)
            if type_label not in grouped:
                grouped[type_label] = {
                    "thickness": slab_thickness_m,
                    "count": 0,
                    "net_area": 0.0,
                    "net_volume": 0.0,
                }
            else:
                grouped[type_label]["thickness"] = max(grouped[type_label]["thickness"], slab_thickness_m)

            grouped[type_label]["count"] += 1
            grouped[type_label]["net_area"] += self._quantity(element, cfg.QTO_QUANTITY_NET_AREA, 0.0)
            grouped[type_label]["net_volume"] += self._quantity(element, cfg.QTO_QUANTITY_NET_VOLUME, 0.0)

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            count = item["count"]
            net_area_value = item["net_area"] / count if count > 0 else 0.0
            total_net_volume = item["net_volume"]
            net_volume_value = total_net_volume / count if count > 0 else 0.0
            rows.append(
                [
                    f"{cfg.QTO_ITEM_PREFIX_SLAB}.{index}",
                    type_label,
                    str(count),
                    self._fmt_number(item["thickness"]),
                    self._fmt_number(net_area_value),
                    self._fmt_number(net_volume_value),
                    self._fmt_number(total_net_volume),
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
                    "thickness": self._quantity(element, cfg.QTO_QUANTITY_WIDTH, 0.0),
                    "net_area": 0.0,
                }

            side_area = self._quantity(element, cfg.QTO_QUANTITY_NET_SIDE_AREA, 0.0)
            area = self._quantity(element, cfg.QTO_QUANTITY_NET_AREA, 0.0)
            grouped[type_label]["net_area"] += side_area if side_area > 0 else area

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=start_index):
            item = grouped[type_label]
            rows.append(
                [
                    f"{item_prefix}.{index}",
                    type_label,
                    self._fmt_number(item["thickness"]),
                    self._fmt_number(item["net_area"]),
                ]
            )
        return rows
    """ aggregate railing elements into rows grouped by type, calculating count, height, and length. """
    def _aggregate_railing_rows(self, railings: list[dict], item_prefix: str) -> list[list[str]]:
        grouped: dict[str, dict] = {}

        for element in railings:
            type_label = self._type_label(element)
            if type_label not in grouped:
                grouped[type_label] = {
                    "height_cm": self._property(element, cfg.QTO_PSET_RAILING_COMMON, cfg.QTO_PROPERTY_HEIGHT, 0.0),
                    "count": 0,
                    "length_m": 0.0,
                }

            grouped[type_label]["count"] += 1
            grouped[type_label]["length_m"] += self._to_meters(
                self._quantity(element, cfg.QTO_QUANTITY_LENGTH, 0.0)
            )

        rows = []
        for index, type_label in enumerate(sorted(grouped.keys()), start=1):
            item = grouped[type_label]
            rows.append(
                [
                    f"{item_prefix}.{index}",
                    type_label,
                    str(item["count"]),
                    self._fmt_number(item["height_cm"]),
                    self._fmt_number(item["length_m"]),
                ]
            )
        return rows

    def _empty_row(self, size: int) -> list[list[str]]:
        row = [cfg.QTO_EMPTY_CELL_VALUE] * size
        return [row]

    def _append_concrete_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        try:
            elements.append(Paragraph(cfg.QTO_SECTION_CONCRETE_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_6))
            elements.append(Paragraph(cfg.QTO_SECTION_CONCRETE_COLUMN_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_6))
            column_rows = self._aggregate_column_rows(grouped_classes.get(cfg.QTO_CLASS_COLUMN, []))
            elements.append(
                self._build_table(
                    list(cfg.QTO_COLUMN_TABLE_HEADERS),
                    column_rows if column_rows else self._empty_row(len(cfg.QTO_COLUMN_TABLE_HEADERS)),
                    list(cfg.QTO_COLUMN_TABLE_WIDTHS),
                )
            )
            elements.append(Spacer(1, cfg.QTO_SPACER_10))

            elements.append(Paragraph(cfg.QTO_SECTION_CONCRETE_SLAB_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_6))
            slab_rows = self._aggregate_slab_rows(grouped_classes.get(cfg.QTO_CLASS_SLAB, []))
            elements.append(
                self._build_table(
                    list(cfg.QTO_SLAB_TABLE_HEADERS),
                    slab_rows if slab_rows else self._empty_row(len(cfg.QTO_SLAB_TABLE_HEADERS)),
                    list(cfg.QTO_SLAB_TABLE_WIDTHS),
                )
            )
            elements.append(Spacer(1, cfg.QTO_SPACER_12))
        except Exception as error:
            logger.exception("Failed to append QTO concrete section: %s", error)
            raise

    def _append_masonry_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        try:
            elements.append(Paragraph(cfg.QTO_SECTION_MASONRY_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_6))
            walls = grouped_classes.get(cfg.QTO_CLASS_WALL_STANDARD, [])
            external_walls = [w for w in walls if self._masonry_bucket(w) == cfg.QTO_BUCKET_EXTERNAL]
            internal_walls = [w for w in walls if self._masonry_bucket(w) == cfg.QTO_BUCKET_INTERNAL]

            elements.append(Paragraph(cfg.QTO_SECTION_MASONRY_EXTERNAL_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_4))
            masonry_external_rows = self._aggregate_masonry_rows(external_walls, cfg.QTO_ITEM_PREFIX_MASONRY, start_index=1)
            elements.append(
                self._build_table(
                    list(cfg.QTO_MASONRY_TABLE_HEADERS),
                    masonry_external_rows if masonry_external_rows else self._empty_row(len(cfg.QTO_MASONRY_TABLE_HEADERS)),
                    list(cfg.QTO_MASONRY_TABLE_WIDTHS),
                )
            )
            elements.append(Spacer(1, cfg.QTO_SPACER_8))

            elements.append(Paragraph(cfg.QTO_SECTION_MASONRY_INTERNAL_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_4))
            masonry_internal_rows = self._aggregate_masonry_rows(
                internal_walls,
                cfg.QTO_ITEM_PREFIX_MASONRY,
                start_index=(len(masonry_external_rows) + 1),
            )
            elements.append(
                self._build_table(
                    list(cfg.QTO_MASONRY_TABLE_HEADERS),
                    masonry_internal_rows if masonry_internal_rows else self._empty_row(len(cfg.QTO_MASONRY_TABLE_HEADERS)),
                    list(cfg.QTO_MASONRY_TABLE_WIDTHS),
                )
            )
            elements.append(Spacer(1, cfg.QTO_SPACER_12))
        except Exception as error:
            logger.exception("Failed to append QTO masonry section: %s", error)
            raise

    def _append_railing_section(self, elements: list, grouped_classes: dict[str, list[dict]]):
        try:
            elements.append(Paragraph(cfg.QTO_SECTION_RAILING_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_6))
            elements.append(Paragraph(cfg.QTO_SECTION_RAILING_GLASS_TITLE, self.styles[cfg.QA_STYLE_HEADING_2]))
            elements.append(Spacer(1, cfg.QTO_SPACER_4))
            railing_rows = self._aggregate_railing_rows(grouped_classes.get(cfg.QTO_CLASS_RAILING, []), cfg.QTO_ITEM_PREFIX_RAILING)
            elements.append(
                self._build_table(
                    list(cfg.QTO_RAILING_TABLE_HEADERS),
                    railing_rows if railing_rows else self._empty_row(len(cfg.QTO_RAILING_TABLE_HEADERS)),
                    list(cfg.QTO_RAILING_TABLE_WIDTHS),
                )
            )
        except Exception as error:
            logger.exception("Failed to append QTO railing section: %s", error)
            raise

    def generate_pdf_report(self, data: list) -> bytes:
        buffer = BytesIO()
        try:
            if data is None:
                logger.warning("QTO PDF generation received None data; using empty list.")
                data = []
            elif not isinstance(data, list):
                logger.warning("QTO PDF generation expected list data but got %s; using empty list.", type(data).__name__)
                data = []

            logger.info("Starting QTO PDF generation for %d extracted elements.", len(data))
            grouped_classes = self._collect_class_elements(data)
            elements = []
            self._append_concrete_section(elements, grouped_classes)
            self._append_masonry_section(elements, grouped_classes)
            self._append_railing_section(elements, grouped_classes)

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
            logger.info("QTO PDF generation completed successfully.")
            return pdf_bytes
        except Exception as error:
            logger.exception("Error generating QTO PDF report: %s", error)
            raise
        finally:
            try:
                buffer.close()
            except Exception as close_error:
                logger.warning("Failed to close QTO PDF buffer: %s", close_error)
