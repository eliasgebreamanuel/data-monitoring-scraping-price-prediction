from io import BytesIO
from datetime import datetime
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from ..config import Config as cfg
from ..utility.logger import get_logger
from .report import Report

logger = get_logger(__name__)


class BOQReport(Report):
    """Generate a BOQ PDF report using QTO-derived quantities."""

    def __init__(self, context: dict | None = None):
        self.context = dict(context or {})
        self.styles = getSampleStyleSheet()
        self.font_name = self._register_primary_font()

    def _register_primary_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning(cfg.BOQ_LOG_WARNING_FONT_REGISTRATION, error)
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
                    preserveAspectRatio=cfg.BOQ_LOGO_PRESERVE_ASPECT_RATIO,
                    mask=cfg.BOQ_LOGO_MASK,
                )
            except Exception as error:
                logger.warning(cfg.BOQ_LOG_WARNING_LOGO_DRAW, error)

        canvas.setFillColor(cfg.QA_HEADER_TEXT_COLOR)
        canvas.setFont(self.font_name, cfg.QTO_HEADER_TITLE_FONT_SIZE)
        canvas.drawString(
            cfg.QTO_HEADER_TITLE_X,
            banner_y + banner_height - cfg.QTO_HEADER_TITLE_Y_OFFSET,
            cfg.BOQ_HEADER_TITLE_TEXT,
        )

        canvas.setFont(self.font_name, cfg.QTO_HEADER_LABEL_FONT_SIZE)
        labels_y = banner_y + cfg.QTO_HEADER_LABELS_Y_OFFSET
        canvas.drawString(
            cfg.QTO_HEADER_LABEL_PROJECT_X,
            labels_y,
            f"{cfg.QTO_HEADER_LABEL_PROJECT_TEXT}: {self.context.get(cfg.BOQ_CONTEXT_PROJECT_KEY, cfg.BOQ_EMPTY_TEMP_PATH)}",
        )
        canvas.drawString(
            cfg.QTO_HEADER_LABEL_VERSION_X,
            labels_y,
            f"{cfg.QTO_HEADER_LABEL_VERSION_TEXT}: {self.context.get(cfg.BOQ_CONTEXT_VERSION_KEY, cfg.BOQ_EMPTY_TEMP_PATH)}",
        )
        canvas.drawString(
            cfg.QTO_HEADER_LABEL_PHASE_X,
            labels_y,
            f"{cfg.QTO_HEADER_LABEL_PHASE_TEXT}: {self.context.get(cfg.BOQ_CONTEXT_PHASE_KEY, cfg.BOQ_EMPTY_TEMP_PATH)}",
        )
        canvas.drawRightString(
            page_width - cfg.QTO_HEADER_LABEL_DATE_RIGHT_PADDING,
            labels_y,
            datetime.now().strftime(cfg.QTO_DATE_FORMAT),
        )

    def _to_float(self, value, default: float = 0.0) -> float:
        try:
            if value is None:
                return default
            return float(value)
        except (TypeError, ValueError):
            return default

    def _fmt_qty(self, value: float) -> str:
        return format(value, f".{cfg.QTO_NUMBER_DECIMALS}f")

    def _total_net_volume_for_qty(self, elements: list[dict]) -> float:
        grouped: dict[str, dict[str, float | int]] = {}
        for element in elements:
            if not isinstance(element, dict):
                continue
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                continue
            bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
            if not isinstance(bq, dict):
                continue

            type_label = str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))
            if type_label not in grouped:
                grouped[type_label] = {"count": 0, "net_volume": 0.0}

            grouped[type_label]["count"] += 1
            grouped[type_label]["net_volume"] += self._to_float(bq.get(cfg.QTO_QUANTITY_NET_VOLUME), 0.0)

        total = 0.0
        for item in grouped.values():
            net_volume_value = item["net_volume"]
            count = int(item["count"])
            total_net_volume = net_volume_value * count
            total += total_net_volume
        return total

    def _total_masonry_net_area_for_qty(self, elements: list[dict]) -> float:
        grouped: dict[str, dict[str, float | int]] = {}
        for element in elements:
            if not isinstance(element, dict):
                continue
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                continue
            bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
            if not isinstance(bq, dict):
                continue

            type_label = str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))
            if type_label not in grouped:
                grouped[type_label] = {"count": 0, "net_area": 0.0}

            grouped[type_label]["count"] += 1
            side_area = self._to_float(bq.get(cfg.QTO_QUANTITY_NET_SIDE_AREA), 0.0)
            area = self._to_float(bq.get(cfg.QTO_QUANTITY_NET_AREA), 0.0)
            grouped[type_label]["net_area"] += side_area if side_area > 0 else area

        total = 0.0
        for item in grouped.values():
            net_area_value = item["net_area"]
            total += net_area_value
        return total

    def _total_net_area_for_qty(self, elements: list[dict]) -> float:
        grouped: dict[str, dict[str, float | int]] = {}
        for element in elements:
            if not isinstance(element, dict):
                continue
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                continue
            bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
            if not isinstance(bq, dict):
                continue

            type_label = str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))
            if type_label not in grouped:
                grouped[type_label] = {"count": 0, "net_area": 0.0}

            grouped[type_label]["count"] += 1
            side_area = self._to_float(bq.get(cfg.QTO_QUANTITY_NET_SIDE_AREA), 0.0)
            area = self._to_float(bq.get(cfg.QTO_QUANTITY_NET_AREA), 0.0)
            grouped[type_label]["net_area"] += side_area if side_area > 0 else area

        total = 0.0
        for item in grouped.values():
            net_area_value = float(item["net_area"])
            count = int(item["count"])
            total_net_area = net_area_value * count
            total += total_net_area
        return total

    def _total_length_for_qty(self, elements: list[dict]) -> float:
        grouped: dict[str, dict[str, float | int]] = {}
        for element in elements:
            if not isinstance(element, dict):
                continue
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                continue
            bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
            if not isinstance(bq, dict):
                continue

            type_label = str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))
            if type_label not in grouped:
                grouped[type_label] = {"count": 0, "length": 0.0}

            grouped[type_label]["count"] += 1
            grouped[type_label]["length"] += self._to_float(bq.get(cfg.QTO_QUANTITY_LENGTH), 0.0)

        total = 0.0
        for item in grouped.values():
            length_value = float(item["length"])
            count = int(item["count"])
            total_length = length_value * count
            total += total_length
        return total

    def _total_railing_length_for_qty(self, elements: list[dict]) -> float:
        grouped: dict[str, dict[str, float | int]] = {}
        for element in elements:
            if not isinstance(element, dict):
                continue
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                continue
            bq = props.get(cfg.QTO_KEY_BASE_QUANTITIES) or {}
            if not isinstance(bq, dict):
                continue

            type_label = str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))
            if type_label not in grouped:
                grouped[type_label] = {"count": 0, "length": 0.0}

            grouped[type_label]["count"] += 1
            grouped[type_label]["length"] += self._to_float(bq.get(cfg.QTO_QUANTITY_LENGTH), 0.0)

        total = 0.0
        for item in grouped.values():
            length_value = item["length"]
            count = int(item["count"])
            total_length = length_value 
            total += total_length
        return total

    def _is_external(self, element: dict) -> bool:
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            return False
        pset = props.get(cfg.QTO_PSET_WALL_COMMON) or {}
        if not isinstance(pset, dict):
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
            return cfg.QTO_TYPE_UNKNOWN
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            props = {}
        qto = props.get(cfg.QTO_PSET_QTO)
        if isinstance(qto, dict) and qto.get(cfg.QTO_KEY_REFERENCE):
            return str(qto[cfg.QTO_KEY_REFERENCE])
        return str(element.get(cfg.QTO_KEY_IFC_TYPE, cfg.QTO_TYPE_UNKNOWN))

    def _masonry_bucket(self, element: dict) -> str:
        label = self._type_label(element).lower()
        name = str(element.get(cfg.QTO_KEY_NAME, "")).lower()

        if any(token in label for token in cfg.QTO_MASONRY_INTERNAL_TOKENS):
            return cfg.QTO_BUCKET_INTERNAL
        if any(token in name for token in cfg.QTO_MASONRY_INTERNAL_TOKENS):
            return cfg.QTO_BUCKET_INTERNAL

        if any(token in label for token in cfg.QTO_MASONRY_EXTERNAL_TOKENS):
            return cfg.QTO_BUCKET_EXTERNAL
        if any(token in name for token in cfg.QTO_MASONRY_EXTERNAL_TOKENS):
            return cfg.QTO_BUCKET_EXTERNAL

        return cfg.QTO_BUCKET_EXTERNAL if self._is_external(element) else cfg.QTO_BUCKET_INTERNAL

    def _extract_description(self, element: dict) -> str:
        if not isinstance(element, dict):
            return cfg.BOQ_EMPTY_TEMP_PATH
        props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
        if not isinstance(props, dict):
            return cfg.BOQ_EMPTY_TEMP_PATH

        for _, pset in props.items():
            if isinstance(pset, dict):
                value = pset.get(cfg.BOQ_DESCRIPTION_KEY)
                if value:
                    return str(value)

        # Fallback for elements (e.g., railings) where Description is absent.
        qto = props.get(cfg.QTO_PSET_QTO)
        if isinstance(qto, dict) and qto.get(cfg.QTO_KEY_REFERENCE):
            return str(qto[cfg.QTO_KEY_REFERENCE]).replace(
                cfg.BOQ_DESCRIPTION_OLD_SEPARATOR,
                cfg.BOQ_DESCRIPTION_NEW_SEPARATOR,
            )

        for _, pset in props.items():
            if isinstance(pset, dict):
                value = pset.get(cfg.QTO_KEY_REFERENCE)
                if value:
                    return str(value).replace(
                        cfg.BOQ_DESCRIPTION_OLD_SEPARATOR,
                        cfg.BOQ_DESCRIPTION_NEW_SEPARATOR,
                    )
        return cfg.BOQ_EMPTY_TEMP_PATH

    def _group_description(self, elements: list[dict], default: str = cfg.BOQ_EMPTY_TEMP_PATH) -> str:
        for element in elements:
            desc = self._extract_description(element)
            if desc:
                return desc
        return default

    def _build_boq_rows(self, data: list[dict]) -> list[list[str]]:
        columns = [e for e in data if isinstance(e, dict) and e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_COLUMN]
        slabs = [e for e in data if isinstance(e, dict) and e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_SLAB]
        walls = [e for e in data if isinstance(e, dict) and e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_WALL_STANDARD]
        railings = [e for e in data if isinstance(e, dict) and e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_RAILING]

        external_walls = [e for e in walls if self._masonry_bucket(e) == cfg.QTO_BUCKET_EXTERNAL]
        internal_walls = [e for e in walls if self._masonry_bucket(e) == cfg.QTO_BUCKET_INTERNAL]

        qty_111 = self._total_net_volume_for_qty(columns)
        qty_121 = self._total_net_volume_for_qty(slabs)
        qty_210 = self._total_masonry_net_area_for_qty(external_walls)
        qty_220 = self._total_masonry_net_area_for_qty(internal_walls)
        qty_311 = self._total_railing_length_for_qty(railings)

        desc_111 = self._group_description(columns, cfg.BOQ_SECTION_COLUMN_DESC_DEFAULT)
        desc_121 = self._group_description(slabs, cfg.BOQ_SECTION_SLAB_DESC_DEFAULT)
        desc_210 = self._group_description(external_walls, cfg.BOQ_SECTION_MASONRY_EXTERNAL_DESC_DEFAULT)
        desc_220 = self._group_description(internal_walls, cfg.BOQ_SECTION_MASONRY_INTERNAL_DESC_DEFAULT)
        desc_311 = self._group_description(railings, cfg.BOQ_SECTION_RAILING_DESC_DEFAULT)

        empty = cfg.BOQ_EMPTY_TEMP_PATH

        

        return [
            [empty, cfg.BOQ_SECTION_CONCRETE_TITLE, empty, empty, empty, empty],
            [empty, cfg.BOQ_SECTION_COLUMN_TITLE, empty, empty, empty, empty],
            [cfg.BOQ_SECTION_COLUMN_CODE, desc_111, cfg.BOQ_SECTION_COLUMN_UNIT, self._fmt_qty(qty_111), empty, empty],
            [empty, cfg.BOQ_SECTION_SLAB_TITLE, empty, empty, empty, empty],
            [cfg.BOQ_SECTION_SLAB_CODE, desc_121, cfg.BOQ_SECTION_SLAB_UNIT, self._fmt_qty(qty_121), empty, empty],
            [empty, cfg.BOQ_SECTION_MASONRY_TITLE, empty, empty, empty, empty],
            [cfg.BOQ_SECTION_MASONRY_EXTERNAL_CODE, desc_210, cfg.BOQ_SECTION_MASONRY_UNIT, self._fmt_qty(qty_210), empty, empty],
            [cfg.BOQ_SECTION_MASONRY_INTERNAL_CODE, desc_220, cfg.BOQ_SECTION_MASONRY_UNIT, self._fmt_qty(qty_220), empty, empty],
            [empty, cfg.BOQ_SECTION_RAILING_TITLE, empty, empty, empty, empty],
            [cfg.BOQ_SECTION_RAILING_CODE, desc_311, cfg.BOQ_SECTION_RAILING_UNIT, self._fmt_qty(qty_311), empty, empty],
            [empty, cfg.BOQ_SUMMARY_TITLE, empty, empty, empty, empty],
        ]

    def _build_table(self, rows: list[list[str]]) -> Table:
        headers = list(cfg.BOQ_TABLE_HEADERS)
        table = Table(
            [headers] + rows,
            repeatRows=cfg.BOQ_TABLE_REPEAT_ROWS,
            colWidths=list(cfg.BOQ_TABLE_COL_WIDTHS),
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), cfg.QA_COLOR_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), cfg.QA_COLOR_BLACK),
                    ("GRID", (0, 0), (-1, -1), cfg.QTO_TABLE_GRID_WIDTH, cfg.QA_COLOR_GRID),
                    ("FONTNAME", (0, 0), (-1, 0), self.font_name),
                    ("FONTNAME", (0, 1), (-1, -1), cfg.BOQ_TABLE_BODY_FONT_NAME),
                    ("FONTSIZE", (0, 0), (-1, -1), cfg.QTO_TABLE_FONT_SIZE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [cfg.QA_COLOR_WHITE, cfg.QA_COLOR_ALT_ROW]),
                    ("VALIGN", (0, 0), (-1, -1), cfg.QTO_TABLE_VALIGN),
                    ("ALIGN", (0, 0), (-1, 0), cfg.BOQ_TABLE_HEADER_ALIGN),
                    ("ALIGN", (2, 1), (5, -1), cfg.BOQ_TABLE_BODY_ALIGN),
                ]
            )
        )

        # Bold only BOQ section titles and summary carry-forward line.
        for row_index, row in enumerate(rows, start=1):
            description = str(row[1]) if len(row) > 1 else ""
            if (
                re.match(cfg.BOQ_SECTION_TITLE_MAJOR_REGEX, description)
                or re.match(cfg.BOQ_SECTION_TITLE_MINOR_REGEX, description)
                or description.strip().lower() == cfg.BOQ_SUMMARY_TITLE.lower()
            ):
                table.setStyle(TableStyle([("FONTNAME", (1, row_index), (1, row_index), self.font_name)]))

        return table

    def generate_pdf_report(self, data: list) -> bytes:
        buffer = BytesIO()
        try:
            if data is None or not isinstance(data, list):
                logger.warning(cfg.BOQ_LOG_WARNING_INVALID_DATA, type(data).__name__)
                data = []

            logger.info(cfg.BOQ_LOG_INFO_BUILD_START, len(data))

            rows = self._build_boq_rows(data)
            elements = [Spacer(1, cfg.QTO_SPACER_8), self._build_table(rows)]

            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                leftMargin=cfg.QA_REPORT_LEFT_MARGIN,
                rightMargin=cfg.QA_REPORT_RIGHT_MARGIN,
                topMargin=cfg.QA_REPORT_TOP_MARGIN,
                bottomMargin=cfg.QA_REPORT_BOTTOM_MARGIN,
            )
            doc.build(elements, onFirstPage=self._draw_header, onLaterPages=self._draw_header)
            logger.info(cfg.BOQ_LOG_INFO_BUILD_COMPLETE)
            return buffer.getvalue()
        except Exception as error:
            logger.exception(cfg.BOQ_LOG_ERROR_GENERATION, error)
            raise
        finally:
            try:
                buffer.close()
            except Exception as close_error:
                logger.warning(cfg.BOQ_LOG_WARNING_BUFFER_CLOSE, close_error)
