from io import BytesIO
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import re
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from db.connection import get_connection

from ..config import Config as cfg
from ..boq.pricing import BOQPricingResolver
from ..qto.extraction import build_qto_report
from ..utility.logger import get_logger
from .report import Report

logger = get_logger(__name__)


class BOQReport(Report):
    """Generate a BOQ PDF report using QTO-derived quantities."""

    def __init__(self, context: dict | None = None):
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "__init__",
            {"context_keys": sorted((context or {}).keys()) if isinstance(context, dict) else []},
        )
        try:
            self.context = dict(context or {})
            self.styles = getSampleStyleSheet()
            self.font_name = self._register_primary_font()
            self.pricing_resolver = BOQPricingResolver()
            self._init_table_paragraph_styles()
        except Exception as error:
            logger.exception("Failed to initialize BOQ report: %s", error)
            raise

    def _init_table_paragraph_styles(self) -> None:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_init_table_paragraph_styles", {})
        try:
            normal = self.styles["Normal"]
            self.table_header_style = normal.clone("BOQTableHeader")
            self.table_header_style.fontName = self.font_name
            self.table_header_style.fontSize = cfg.QTO_TABLE_FONT_SIZE
            self.table_header_style.leading = cfg.QTO_TABLE_FONT_SIZE + 2

            self.table_body_style = normal.clone("BOQTableBody")
            self.table_body_style.fontName = cfg.BOQ_TABLE_BODY_FONT_NAME
            self.table_body_style.fontSize = cfg.QTO_TABLE_FONT_SIZE
            self.table_body_style.leading = cfg.QTO_TABLE_FONT_SIZE + 2

            self.footnote_style = normal.clone("BOQFootnote")
            self.footnote_style.fontName = cfg.BOQ_TABLE_BODY_FONT_NAME
            self.footnote_style.fontSize = cfg.QTO_TABLE_FONT_SIZE - 1
            self.footnote_style.leading = cfg.QTO_TABLE_FONT_SIZE + 1

            self.table_section_style = normal.clone("BOQTableSection")
            self.table_section_style.fontName = self.font_name
            self.table_section_style.fontSize = cfg.QTO_TABLE_FONT_SIZE
            self.table_section_style.leading = cfg.QTO_TABLE_FONT_SIZE + 2
        except Exception as error:
            logger.exception("Failed in _init_table_paragraph_styles: %s", error)
            raise

    def _cell_paragraph(self, value, style) -> Paragraph:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_cell_paragraph",
            {"value_type": type(value).__name__, "style": getattr(style, "name", None)},
        )
        try:
            text = cfg.BOQ_EMPTY_TEMP_PATH if value is None else str(value)
            text = escape(text).replace("\n", "<br/>")
            return Paragraph(text, style)
        except Exception as error:
            logger.exception("Failed in _cell_paragraph: %s", error)
            raise

    def _register_primary_font(self) -> str:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_register_primary_font", {})
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning(cfg.BOQ_LOG_WARNING_FONT_REGISTRATION, error)
            return cfg.QA_FONT_FALLBACK_NAME

    def _draw_header(self, canvas, doc):
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_draw_header",
            {"canvas_type": type(canvas).__name__, "doc_type": type(doc).__name__},
        )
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
                f"{cfg.QTO_HEADER_LABEL_PHASE_TEXT}: {self.get_phase_meaning(self.context.get(cfg.BOQ_CONTEXT_PHASE_KEY, ''))}",
            )
            canvas.drawRightString(
                page_width - cfg.QTO_HEADER_LABEL_DATE_RIGHT_PADDING,
                labels_y,
                datetime.now().strftime(cfg.QTO_DATE_FORMAT),
            )

            footer_y = cfg.BOQ_FOOTNOTE_BOX_BOTTOM_MARGIN
            footer_h = cfg.BOQ_FOOTNOTE_BOX_HEIGHT
            footer_x = cfg.BOQ_FOOTNOTE_BOX_SIDE_MARGIN
            footer_w = page_width - (cfg.BOQ_FOOTNOTE_BOX_SIDE_MARGIN * 2)

            canvas.setFillColor(cfg.QA_COLOR_WHITE)
            canvas.setStrokeColor(cfg.QA_COLOR_GREEN)
            canvas.rect(footer_x, footer_y, footer_w, footer_h, stroke=1, fill=1)

            # Pick footnote text and currency based on report country context.
            country = str(self.context.get(cfg.BOQ_CONTEXT_COUNTRY_KEY, "") or "").strip()
            country_norm = country.lower()
            if "ital" in country_norm:
                footnote = f"{cfg.BOQ_FOOTNOTE_TEXT_ITALY}"
            elif "ethiop" in country_norm:
                footnote = f"{cfg.BOQ_FOOTNOTE_TEXT_ETHIOPIA}"
            else:
                # Keep footnote visible even when country is missing.
                footnote = (
                    f"{cfg.BOQ_FOOTNOTE_TEXT_ITALY}  | "
                    f"{cfg.BOQ_FOOTNOTE_TEXT_ETHIOPIA} "
                )

            canvas.setFillColor(cfg.QA_COLOR_BLACK)
            canvas.setFont(cfg.BOQ_TABLE_BODY_FONT_NAME, cfg.BOQ_FOOTNOTE_FONT_SIZE)
            canvas.drawCentredString(
                page_width / 2,
                footer_y + (footer_h / 2) - 3,
                footnote,
            )
        except Exception as error:
            logger.exception("Failed to draw BOQ report header: %s", error)
            raise

    def _to_float(self, value, default: float = 0.0) -> float:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_to_float",
            {"value_type": type(value).__name__, "default": default},
        )
        try:
            if value is None:
                return default
            return float(value)
        except (TypeError, ValueError) as error:
            logger.debug(
                "Failed to convert value to float in BOQ report: value=%r default=%s error=%s",
                value,
                default,
                error,
            )
            return default

    def _fmt_qty(self, value: float) -> str:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_fmt_qty", {"value": value})
        try:
            return format(value, f".{cfg.QTO_NUMBER_DECIMALS}f")
        except Exception as error:
            logger.exception("Failed in _fmt_qty: %s", error)
            raise

    def _to_meters(self, value: float) -> float:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_to_meters", {"value": value})
        try:
            return self._to_float(value, 0.0) * cfg.QTO_LENGTH_TO_METER_FACTOR
        except Exception as error:
            logger.exception("Failed in _to_meters: %s", error)
            raise

    def _qto_totals(self, elements: list[dict]) -> dict:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_qto_totals",
            {"elements_count": len(elements) if isinstance(elements, list) else None},
        )
        try:
            if not isinstance(elements, list):
                logger.warning(
                    "Expected list input for QTO total computation but got %s; using empty list.",
                    type(elements).__name__,
                )
                elements = []
            _, totals = build_qto_report(elements)
            if not isinstance(totals, dict):
                logger.warning("QTO totals were not returned as dict; using empty totals.")
                return {}
            return totals
        except Exception as error:
            logger.exception("Failed to compute QTO totals for BOQ report: %s", error)
            raise

    def _total_net_volume_from_qto(self, elements: list[dict]) -> float:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_total_net_volume_from_qto",
            {"elements_count": len(elements) if isinstance(elements, list) else None},
        )
        try:
            return self._to_float(self._qto_totals(elements).get(cfg.QTO_QUANTITY_NET_VOLUME), 0.0)
        except Exception as error:
            logger.exception("Failed in _total_net_volume_from_qto: %s", error)
            raise

    def _total_length_from_qto(self, elements: list[dict]) -> float:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_total_length_from_qto",
            {"elements_count": len(elements) if isinstance(elements, list) else None},
        )
        try:
            raw_length = self._to_float(self._qto_totals(elements).get(cfg.QTO_QUANTITY_LENGTH), 0.0)
            return self._to_meters(raw_length)
        except Exception as error:
            logger.exception("Failed in _total_length_from_qto: %s", error)
            raise

    def _total_masonry_area_from_qto(self, elements: list[dict]) -> float:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_total_masonry_area_from_qto",
            {"elements_count": len(elements) if isinstance(elements, list) else None},
        )
        try:
            totals = self._qto_totals(elements)
            side_area = self._to_float(totals.get(cfg.QTO_QUANTITY_NET_SIDE_AREA), 0.0)
            return side_area if side_area > 0 else self._to_float(totals.get(cfg.QTO_QUANTITY_NET_AREA), 0.0)
        except Exception as error:
            logger.exception("Failed in _total_masonry_area_from_qto: %s", error)
            raise

    def _is_external(self, element: dict) -> bool:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_is_external", {"element_type": type(element).__name__})
        try:
            if not isinstance(element, dict):
                logger.warning("Invalid element type in _is_external: %s", type(element).__name__)
                return False
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                logger.warning("Invalid properties type in _is_external: %s", type(props).__name__)
                return False
            pset = props.get(cfg.QTO_PSET_WALL_COMMON) or {}
            if not isinstance(pset, dict):
                logger.warning("Invalid wall pset type in _is_external: %s", type(pset).__name__)
                return False
            value = pset.get(cfg.QTO_KEY_IS_EXTERNAL)

            if isinstance(value, bool):
                return value
            if isinstance(value, (int, float)):
                return bool(value)
            if isinstance(value, str):
                return value.strip().lower() in cfg.QTO_IS_EXTERNAL_TRUE_VALUES
            return False
        except Exception as error:
            logger.exception("Failed in _is_external: %s", error)
            raise

    def _type_label(self, element: dict) -> str:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_type_label", {"element_type": type(element).__name__})
        try:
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
        except Exception as error:
            logger.exception("Failed in _type_label: %s", error)
            raise

    def _masonry_bucket(self, element: dict) -> str:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_masonry_bucket", {"element_type": type(element).__name__})
        try:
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
        except Exception as error:
            logger.exception("Failed in _masonry_bucket: %s", error)
            raise

    def _extract_description(self, element: dict) -> str:
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_extract_description", {"element_type": type(element).__name__})
        try:
            if not isinstance(element, dict):
                return cfg.BOQ_EMPTY_TEMP_PATH
            props = element.get(cfg.QTO_KEY_PROPERTIES) or {}
            if not isinstance(props, dict):
                return cfg.BOQ_EMPTY_TEMP_PATH

            for _, pset in props.items():
                if isinstance(pset, dict):
                    value = pset.get(cfg.BOQ_DESCRIPTION_KEY)
                    if value:
                        return re.sub(r"\bRenforced\b", "Reinforced", str(value), flags=re.IGNORECASE)

            # Fallback for elements (e.g., railings) where Description is absent.
            qto = props.get(cfg.QTO_PSET_QTO)
            if isinstance(qto, dict) and qto.get(cfg.QTO_KEY_REFERENCE):
                normalized = str(qto[cfg.QTO_KEY_REFERENCE]).replace(
                    cfg.BOQ_DESCRIPTION_OLD_SEPARATOR,
                    cfg.BOQ_DESCRIPTION_NEW_SEPARATOR,
                )
                return re.sub(r"\bRenforced\b", "Reinforced", normalized, flags=re.IGNORECASE)

            for _, pset in props.items():
                if isinstance(pset, dict):
                    value = pset.get(cfg.QTO_KEY_REFERENCE)
                    if value:
                        normalized = str(value).replace(
                            cfg.BOQ_DESCRIPTION_OLD_SEPARATOR,
                            cfg.BOQ_DESCRIPTION_NEW_SEPARATOR,
                        )
                        return re.sub(r"\bRenforced\b", "Reinforced", normalized, flags=re.IGNORECASE)
            return cfg.BOQ_EMPTY_TEMP_PATH
        except Exception as error:
            logger.exception("Failed in _extract_description: %s", error)
            raise

    def _group_description(self, elements: list[dict], default: str = cfg.BOQ_EMPTY_TEMP_PATH) -> str:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_group_description",
            {"elements_count": len(elements) if isinstance(elements, list) else None, "default": default},
        )
        try:
            for element in elements:
                desc = self._extract_description(element)
                if desc:
                    return desc
            return default
        except Exception as error:
            logger.exception("Failed in _group_description: %s", error)
            raise

    def _extract_thickness_mm_from_text(self, text: str) -> float | None:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_extract_thickness_mm_from_text",
            {"text_type": type(text).__name__},
        )
        try:
            if not text or not isinstance(text, str):
                return None
            match = re.search(r"(\d+(?:\.\d+)?)\s*(mm|cm|m)\b", text.lower())
            if not match:
                return None
            value = float(match.group(1))
            unit = match.group(2)
            if unit == "mm":
                return value
            if unit == "cm":
                return value * 10
            return value * 1000
        except Exception as error:
            logger.exception("Failed in _extract_thickness_mm_from_text: %s", error)
            return None

    def _masonry_thickness_mm(self, element: dict) -> float | None:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_masonry_thickness_mm",
            {"element_type": type(element).__name__},
        )
        try:
            if not isinstance(element, dict):
                return None

            description = self._extract_description(element)
            thickness = self._extract_thickness_mm_from_text(description)
            if thickness is not None:
                return thickness

            name = str(element.get(cfg.QTO_KEY_NAME, ""))
            thickness = self._extract_thickness_mm_from_text(name)
            if thickness is not None:
                return thickness

            type_label = self._type_label(element)
            return self._extract_thickness_mm_from_text(type_label)
        except Exception as error:
            logger.exception("Failed in _masonry_thickness_mm: %s", error)
            return None

    def _format_money(self, value) -> str:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_format_money",
            {"value_type": type(value).__name__},
        )
        try:
            # Accept numeric types or Decimal-compatible strings. Country-aware suffix is applied by caller.
            if value is None:
                return cfg.BOQ_EMPTY_TEMP_PATH
            decimal_value = value if isinstance(value, Decimal) else Decimal(str(value))
            return format(decimal_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")
        except Exception as error:
            logger.warning("Failed to format BOQ money value %r: %s", value, error)
            return cfg.BOQ_EMPTY_TEMP_PATH

    def _category_for_section(self, section: str) -> str:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_category_for_section",
            {"section": section},
        )
        try:
            section_text = str(section or "").lower()
            if "masonry" in section_text or "masonry" in section_text:
                return "masonry"
            if "railing" in section_text:
                return "railing"
            return "concrete"
        except Exception as error:
            logger.exception("Failed to resolve BOQ section category: %s", error)
            return ""

    def _currency_code_for_country(self, country: str) -> str:
        try:
            if not country:
                return ""
            norm = str(country).strip().lower()
            if "ital" in norm:
                return "EUR"
            if "ethiop" in norm:
                return "ETB"
            return ""
        except Exception:
            return ""

    def _priced_row(
        self,
        *,
        code: str,
        description: str,
        unit: str,
        quantity: float,
        category: str,
        resolver: BOQPricingResolver,
    ) -> list[str]:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_priced_row",
            {"code": code, "unit": unit, "quantity": quantity, "category": category},
        )
        try:
            country = str(self.context.get(cfg.BOQ_CONTEXT_COUNTRY_KEY, "") or "")
            currency_code = self._currency_code_for_country(country)
            pricing = resolver.lookup_rate_amount(
                quantity=quantity,
                description=description,
                unit=unit,
                category=category,
                boq_code=code,
                country=country,
            )
            if pricing.matched:
                rate = self._format_money(pricing.rate)
                amount = self._format_money(pricing.amount)
                if currency_code:
                    rate = f"{rate} {currency_code}"
                    amount = f"{amount} {currency_code}"
            else:
                rate = cfg.BOQ_EMPTY_TEMP_PATH
                amount = cfg.BOQ_EMPTY_TEMP_PATH

            return [code, description, unit, self._fmt_qty(quantity), rate, amount]
        except Exception as error:
            logger.exception("Failed to build priced BOQ row: %s", error)
            return [code, description, unit, self._fmt_qty(quantity), cfg.BOQ_EMPTY_TEMP_PATH, cfg.BOQ_EMPTY_TEMP_PATH]

    def _build_boq_rows(self, data: list[dict], pricing_connection=None) -> list[list[str]]:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_build_boq_rows",
            {"data_count": len(data) if isinstance(data, list) else None, "pricing_connection": type(pricing_connection).__name__ if pricing_connection is not None else None},
        )
        try:
            if not isinstance(data, list):
                logger.warning("BOQ row build expected list data but got %s; using empty list.", type(data).__name__)
                data = []

            resolver = self.pricing_resolver if pricing_connection is None else BOQPricingResolver(connection=pricing_connection)

            valid_elements = [e for e in data if isinstance(e, dict)]
            skipped_invalid = len(data) - len(valid_elements)
            if skipped_invalid:
                logger.info("Skipped %d invalid elements while building BOQ rows.", skipped_invalid)

            columns = [e for e in valid_elements if e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_COLUMN]
            slabs = [e for e in valid_elements if e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_SLAB]
            walls = [e for e in valid_elements if e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_WALL_STANDARD]
            railings = [e for e in valid_elements if e.get(cfg.QTO_KEY_IFC_TYPE) == cfg.QTO_CLASS_RAILING]

            external_walls = [e for e in walls if self._masonry_bucket(e) == cfg.QTO_BUCKET_EXTERNAL]
            internal_walls = [e for e in walls if self._masonry_bucket(e) == cfg.QTO_BUCKET_INTERNAL]

            qty_111 = self._total_net_volume_from_qto(columns)
            qty_121 = self._total_net_volume_from_qto(slabs)
            qty_210 = self._total_masonry_area_from_qto(external_walls)
            qty_220 = self._total_masonry_area_from_qto(internal_walls)
            qty_311 = self._total_length_from_qto(railings)

            desc_111 = self._group_description(columns, cfg.BOQ_SECTION_COLUMN_DESC_DEFAULT)
            desc_121 = self._group_description(slabs, cfg.BOQ_SECTION_SLAB_DESC_DEFAULT)
            desc_210 = self._group_description(external_walls, cfg.BOQ_SECTION_MASONRY_EXTERNAL_DESC_DEFAULT)
            desc_220 = self._group_description(internal_walls, cfg.BOQ_SECTION_MASONRY_INTERNAL_DESC_DEFAULT)
            desc_311 = self._group_description(railings, cfg.BOQ_SECTION_RAILING_DESC_DEFAULT)

            empty = cfg.BOQ_EMPTY_TEMP_PATH

            return [
                [empty, cfg.BOQ_SECTION_CONCRETE_TITLE, empty, empty, empty, empty],
                [empty, cfg.BOQ_SECTION_COLUMN_TITLE, empty, empty, empty, empty],
                self._priced_row(
                    code=cfg.BOQ_SECTION_COLUMN_CODE,
                    description=desc_111,
                    unit=cfg.BOQ_SECTION_COLUMN_UNIT,
                    quantity=qty_111,
                    category=self._category_for_section(cfg.BOQ_SECTION_COLUMN_TITLE),
                    resolver=resolver,
                ),
                [empty, cfg.BOQ_SECTION_SLAB_TITLE, empty, empty, empty, empty],
                self._priced_row(
                    code=cfg.BOQ_SECTION_SLAB_CODE,
                    description=desc_121,
                    unit=cfg.BOQ_SECTION_SLAB_UNIT,
                    quantity=qty_121,
                    category=self._category_for_section(cfg.BOQ_SECTION_SLAB_TITLE),
                    resolver=resolver,
                ),
                [empty, cfg.BOQ_SECTION_MASONRY_TITLE, empty, empty, empty, empty],
                self._priced_row(
                    code=cfg.BOQ_SECTION_MASONRY_EXTERNAL_CODE,
                    description=desc_210,
                    unit=cfg.BOQ_SECTION_MASONRY_UNIT,
                    quantity=qty_210,
                    category=self._category_for_section(cfg.BOQ_SECTION_MASONRY_TITLE),
                    resolver=resolver,
                ),
                self._priced_row(
                    code=cfg.BOQ_SECTION_MASONRY_INTERNAL_CODE,
                    description=desc_220,
                    unit=cfg.BOQ_SECTION_MASONRY_UNIT,
                    quantity=qty_220,
                    category=self._category_for_section(cfg.BOQ_SECTION_MASONRY_TITLE),
                    resolver=resolver,
                ),
                [empty, cfg.BOQ_SECTION_RAILING_TITLE, empty, empty, empty, empty],
                self._priced_row(
                    code=cfg.BOQ_SECTION_RAILING_CODE,
                    description=desc_311,
                    unit=cfg.BOQ_SECTION_RAILING_UNIT,
                    quantity=qty_311,
                    category=self._category_for_section(cfg.BOQ_SECTION_RAILING_TITLE),
                    resolver=resolver,
                ),
            ]
        except Exception as error:
            logger.exception("Failed in _build_boq_rows: %s", error)
            raise

    def _build_table(self, rows: list[list[str]]) -> Table:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_build_table",
            {"rows_count": len(rows) if isinstance(rows, list) else None},
        )
        try:
            headers = list(cfg.BOQ_TABLE_HEADERS)

            wrapped_headers = [self._cell_paragraph(h, self.table_header_style) for h in headers]
            wrapped_rows = []
            for row in rows:
                description = str(row[1]) if len(row) > 1 else ""
                is_section_title = bool(
                    re.match(cfg.BOQ_SECTION_TITLE_MAJOR_REGEX, description)
                    or re.match(cfg.BOQ_SECTION_TITLE_MINOR_REGEX, description)
                )

                wrapped_row = []
                for col_idx, cell in enumerate(row):
                    if is_section_title and col_idx == 1:
                        wrapped_row.append(self._cell_paragraph(cell, self.table_section_style))
                    else:
                        wrapped_row.append(self._cell_paragraph(cell, self.table_body_style))
                wrapped_rows.append(wrapped_row)

            table = Table(
                [wrapped_headers] + wrapped_rows,
                repeatRows=cfg.BOQ_TABLE_REPEAT_ROWS,
                colWidths=list(cfg.BOQ_TABLE_COL_WIDTHS),
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), cfg.QA_COLOR_GREEN),
                        ("TEXTCOLOR", (0, 0), (-1, 0), cfg.QA_COLOR_BLACK),
                        ("GRID", (0, 0), (-1, -1), cfg.QTO_TABLE_GRID_WIDTH, cfg.QA_COLOR_GRID),
                        ("FONTSIZE", (0, 0), (-1, -1), cfg.QTO_TABLE_FONT_SIZE),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [cfg.QA_COLOR_WHITE, cfg.QA_COLOR_ALT_ROW]),
                        ("VALIGN", (0, 0), (-1, -1), cfg.QTO_TABLE_VALIGN),
                        ("ALIGN", (0, 0), (-1, 0), cfg.BOQ_TABLE_HEADER_ALIGN),
                        ("ALIGN", (2, 1), (5, -1), cfg.BOQ_TABLE_BODY_ALIGN),
                    ]
                )
            )

            return table
        except Exception as error:
            logger.exception("Failed to build BOQ table: %s", error)
            raise

    def _extract_section_totals(self, rows: list[list[str]]) -> dict[str, dict]:
        """Extract quantity, rate, and amount totals for each BOQ section."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_extract_section_totals",
            {"rows_count": len(rows) if isinstance(rows, list) else None},
        )
        try:
            section_totals = {}
            for row in rows:
                if len(row) >= 6:
                    code = str(row[0]).strip()
                    description = str(row[1]).strip()
                    amount_str = str(row[5]).strip()

                    # Check if this is a data row (not section header, not empty)
                    if code and code != cfg.BOQ_EMPTY_TEMP_PATH and not re.match(cfg.BOQ_SECTION_TITLE_MAJOR_REGEX, description):
                        # Match to one of the grouped section prefixes.
                        for group_code, group_name in cfg.BOQ_SUMMARY_GROUPS:
                            if code.startswith(f"{group_code}."):
                                try:
                                    # Strip any trailing currency codes (e.g. "12769.87 ETB") before conversion.
                                    numeric_match = re.search(r"([-+]?\d+(?:\.\d+)?)", amount_str)
                                    if numeric_match:
                                        amount = float(numeric_match.group(1))
                                    else:
                                        amount = 0.0

                                    if group_code not in section_totals:
                                        section_totals[group_code] = {
                                            "name": group_name,
                                            "amount": 0.0,
                                        }

                                    section_totals[group_code]["amount"] += amount
                                except (ValueError, TypeError) as convert_error:
                                    logger.debug("Failed to convert row values: %s", convert_error)
                                break
            return section_totals
        except Exception as error:
            logger.exception("Failed in _extract_section_totals: %s", error)
            raise

    def _build_summary_table(self, rows: list[list[str]]) -> Table:
        """Build a summary table with totals for each section."""
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "_build_summary_table",
            {"rows_count": len(rows) if isinstance(rows, list) else None},
        )
        try:
            section_totals = self._extract_section_totals(rows)

            # Build summary rows in the order defined in config.
            summary_rows = []
            total_amount = 0.0
            display_index = 1

            # Determine currency code from report context
            currency_code = self._currency_code_for_country(str(self.context.get(cfg.BOQ_CONTEXT_COUNTRY_KEY, "") or ""))

            for group_code, group_name in cfg.BOQ_SUMMARY_GROUPS:
                if group_code in section_totals:
                    data = section_totals[group_code]
                    amount = data["amount"]
                    display_amount = f"{amount:.2f}" if amount > 0 else cfg.BOQ_EMPTY_TEMP_PATH
                    if display_amount and currency_code:
                        display_amount = f"{display_amount} {currency_code}"
                    summary_rows.append([
                        str(display_index),
                        group_name,
                        display_amount,
                    ])
                    total_amount += amount
                    display_index += 1

            total_display = f"{total_amount:.2f}" if total_amount > 0 else cfg.BOQ_EMPTY_TEMP_PATH
            if total_display and currency_code:
                total_display = f"{total_display} {currency_code}"
            summary_rows.append([
                cfg.BOQ_SUMMARY_TOTAL_LABEL,
                cfg.BOQ_SUMMARY_TOTAL_DESCRIPTION,
                total_display,
            ])

            # Build table
            headers = list(cfg.BOQ_SUMMARY_TABLE_HEADERS)
            wrapped_headers = [self._cell_paragraph(h, self.table_header_style) for h in headers]
            wrapped_rows = []

            for row_index, row in enumerate(summary_rows):
                is_total_row = row_index == len(summary_rows) - 1
                wrapped_row = []
                for cell in row:
                    style = self.table_section_style if is_total_row else self.table_body_style
                    wrapped_row.append(self._cell_paragraph(cell, style))
                wrapped_rows.append(wrapped_row)

            table = Table(
                [wrapped_headers] + wrapped_rows,
                colWidths=list(cfg.BOQ_SUMMARY_TABLE_COL_WIDTHS),
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), cfg.QA_COLOR_GREEN),
                        ("TEXTCOLOR", (0, 0), (-1, 0), cfg.QA_COLOR_BLACK),
                        ("GRID", (0, 0), (-1, -1), cfg.QTO_TABLE_GRID_WIDTH, cfg.QA_COLOR_GRID),
                        ("FONTSIZE", (0, 0), (-1, -1), cfg.QTO_TABLE_FONT_SIZE),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [cfg.QA_COLOR_WHITE, cfg.QA_COLOR_ALT_ROW]),
                        ("VALIGN", (0, 0), (-1, -1), cfg.QTO_TABLE_VALIGN),
                        ("ALIGN", (0, 0), (-1, 0), cfg.BOQ_TABLE_HEADER_ALIGN),
                        ("ALIGN", (2, 1), (2, -1), cfg.BOQ_TABLE_BODY_ALIGN),
                    ]
                )
            )

            return table
        except Exception as error:
            logger.exception("Failed to build summary table: %s", error)
            raise

    def generate_pdf_report(self, data: list) -> bytes:
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "generate_pdf_report",
            {"data_count": len(data) if isinstance(data, list) else None},
        )
        buffer = BytesIO()
        try:
            if data is None or not isinstance(data, list):
                logger.warning(cfg.BOQ_LOG_WARNING_INVALID_DATA, type(data).__name__)
                data = []

            logger.info(cfg.BOQ_LOG_INFO_BUILD_START, len(data))

            try:
                with get_connection() as conn:
                    rows = self._build_boq_rows(data, pricing_connection=conn)
            except Exception as pricing_error:
                logger.warning("BOQ pricing database unavailable; building report without rates: %s", pricing_error)
                rows = self._build_boq_rows(data)

            # Build main BOQ table
            elements = [Spacer(1, cfg.QTO_SPACER_8), self._build_table(rows)]

            # Add summary page
            summary_title_style = self.styles["Heading2"].clone("SummaryTitle")
            summary_title_style.fontName = self.font_name
            summary_title_style.fontSize = cfg.BOQ_SUMMARY_TITLE_FONT_SIZE
            summary_title_style.spaceAfter = cfg.BOQ_SUMMARY_SPACER_HEIGHT

            elements.append(PageBreak())
            elements.append(Paragraph(cfg.BOQ_SUMMARY_TITLE, summary_title_style))
            elements.append(Spacer(1, cfg.BOQ_SUMMARY_SPACER_HEIGHT))
            elements.append(self._build_summary_table(rows))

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
