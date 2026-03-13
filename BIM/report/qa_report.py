from io import BytesIO
from copy import copy

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    ListFlowable,
    Table,
    TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from ..config import Config as cfg

from ..utility.logger import get_logger
from .report import Report

logger = get_logger(__name__)

"""
QA report class that generates a PDF report from the given data.
"""
class QAReport(Report):

    def __init__(self):
        self.font_name = self._register_arial_black_font()

        self.styles = getSampleStyleSheet()

        self.styles[cfg.QA_STYLE_BODY_TEXT].fontName = self.font_name
        self.styles[cfg.QA_STYLE_HEADING_1].fontName = self.font_name
        self.styles[cfg.QA_STYLE_HEADING_2].fontName = self.font_name
        self.styles[cfg.QA_STYLE_HEADING_3].fontName = self.font_name

        self.table_cell_style = copy(self.styles[cfg.QA_STYLE_BODY_TEXT])
        self.table_cell_style.fontName = self.font_name
        self.table_cell_style.fontSize = cfg.QA_TABLE_FONT_SIZE
        self.table_cell_style.leading = max(
            cfg.QA_TABLE_FONT_SIZE + 2, self.table_cell_style.leading
        )

    def _register_arial_black_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning(cfg.QA_LOG_WARNING_FONT_REGISTRATION, error)
            return cfg.QA_FONT_FALLBACK_NAME

    # Formatting helpers

    def create_heading(self, level: int, text: str):
        heading_style = cfg.QA_HEADING_STYLE_BY_LEVEL.get(level, cfg.QA_STYLE_HEADING_3)
        return Paragraph(text, self.styles[heading_style])

    def create_normal_text(self, text: str):
        return Paragraph(text, self.styles[cfg.QA_STYLE_BODY_TEXT])

    def create_bullet_list(self, items: list):
        return ListFlowable(
            [Paragraph(item, self.styles[cfg.QA_STYLE_BODY_TEXT]) for item in items],
            bulletType=cfg.QA_BULLET_TYPE,
        )

    def create_numbered_list(self, items: list):
        return ListFlowable(
            [Paragraph(item, self.styles[cfg.QA_STYLE_BODY_TEXT]) for item in items],
            bulletType=cfg.QA_NUMBERED_BULLET_TYPE,
            bulletFormat=cfg.QA_NUMBERED_BULLET_FORMAT,
        )

    # Data processing helpers

    def _validate_data(self, data):
        if data is None:
            raise ValueError(cfg.QA_REPORT_NONE_ERROR)

        if not isinstance(data, list):
            raise TypeError(cfg.QA_REPORT_LIST_TYPE_ERROR.format(type_name=type(data).__name__))

    def _aggregate_severity_to_categories(self, data: list) -> dict:
        severity_to_categories = {}

        for top_level_check in data:
            if not isinstance(top_level_check, dict):
                continue

            for severity_label, categories in top_level_check.items():
                severity_to_categories[severity_label] = categories

        return severity_to_categories

    def _format_category_name(self, raw_category_name: str) -> str:
        words = str(raw_category_name).replace(
            cfg.QA_CATEGORY_NAME_SEPARATOR_OLD,
            cfg.QA_CATEGORY_NAME_SEPARATOR_NEW,
        ).split()

        return " ".join(
            [
                w.upper()
                if w.lower() == cfg.QA_CATEGORY_NAME_ACRONYM
                else w.capitalize()
                for w in words
            ]
        )

    # Table builders
 
    def _build_category_table_data(self, checks: list) -> list:

        table_data = [list(cfg.QA_TABLE_COL_HEADERS)]
        row_index = 1

        for check in checks or []:

            if not isinstance(check, dict):
                continue

            issue_type = str(check.get(cfg.QA_CHECK_ISSUE_TYPE_KEY, ""))

            for e in check.get(cfg.QA_CHECK_DATA_KEY, []) or []:

                if not isinstance(e, dict):
                    continue

                table_data.append(
                    [
                        row_index,
                        Paragraph(
                            str(e.get(cfg.QA_ELEMENT_NAME_KEY, "")),
                            self.table_cell_style,
                        ),
                        Paragraph(
                            str(e.get(cfg.QA_ELEMENT_ID_KEY, "")),
                            self.table_cell_style,
                        ),
                        Paragraph(
                            str(e.get(cfg.QA_GLOBAL_ID_KEY, "")),
                            self.table_cell_style,
                        ),
                        Paragraph(issue_type, self.table_cell_style),
                    ]
                )

                row_index += 1

        return table_data

    def _build_category_table(self, table_data: list) -> Table:

        table = Table(
            table_data,
            repeatRows=1,
            colWidths=list(cfg.QA_TABLE_COL_WIDTHS),
        )

        table.setStyle(TableStyle(cfg.QA_TableStyle))

        return table

    # PDF building helpers

    def _draw_header(self, canvas, doc):
        """
        Draws the static header on each page:
        - White page background
        - Top-left logo
        - Full-width green banner with white text
        """
        page_width, page_height = A4

        # Full-page white background
        canvas.setFillColor(cfg.QA_PAGE_BACKGROUND_COLOR)
        canvas.rect(0, 0, page_width, page_height, stroke=0, fill=1)

        # Header area dimensions
        top_margin = cfg.QA_HEADER_TOP_MARGIN
        banner_height = cfg.QA_HEADER_BANNER_HEIGHT
        banner_y = page_height - top_margin - banner_height

        # Draw green banner across full width
        canvas.setFillColor(cfg.QA_HEADER_BANNER_COLOR)
        canvas.rect(0, banner_y, page_width, banner_height, stroke=0, fill=1)

        # Logo at top-left, slightly above the banner
        if getattr(cfg, cfg.QA_LOGO_PATH_ATTR, None):
            try:
                logo_height = cfg.QA_HEADER_LOGO_HEIGHT
                logo_width = cfg.QA_HEADER_LOGO_WIDTH
                logo_x = cfg.QA_HEADER_LOGO_X
                logo_y = page_height - top_margin - logo_height + cfg.QA_HEADER_LOGO_Y_OFFSET
                canvas.drawImage(
                    cfg.QA_LOGO_PATH,
                    logo_x,
                    logo_y,
                    width=logo_width,
                    height=logo_height,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception as error:
                logger.warning(cfg.QA_LOG_WARNING_LOGO_DRAW, error)

        # Text on banner (white)
        canvas.setFillColor(cfg.QA_HEADER_TEXT_COLOR)

        # Main title
        canvas.setFont(self.font_name, cfg.QA_HEADER_TITLE_FONT_SIZE)
        title_y = banner_y + banner_height - cfg.QA_HEADER_TITLE_Y_OFFSET
        canvas.drawString(cfg.QA_HEADER_TITLE_X, title_y, cfg.QA_HEADER_TITLE_TEXT)

        # Project / Version / Phase labels
        canvas.setFont(self.font_name, cfg.QA_HEADER_LABEL_FONT_SIZE)
        labels_y = banner_y + cfg.QA_HEADER_LABELS_Y_OFFSET
        canvas.drawString(cfg.QA_HEADER_LABEL_PROJECT_X, labels_y, cfg.QA_HEADER_LABEL_PROJECT)
        canvas.drawString(cfg.QA_HEADER_LABEL_VERSION_X, labels_y, cfg.QA_HEADER_LABEL_VERSION)
        canvas.drawString(cfg.QA_HEADER_LABEL_PHASE_X, labels_y, cfg.QA_HEADER_LABEL_PHASE)
        canvas.drawRightString(
            page_width - cfg.QA_HEADER_DATE_RIGHT_PADDING,
            labels_y,
            f"{cfg.QA_HEADER_LABEL_DATE} ",
        )

    def _process_categories(self, elements, categories):

        rendered_any_category = False

        for raw_category_name, checks in categories.items():

            table_data = self._build_category_table_data(checks)

            if len(table_data) == 1:

                continue

            rendered_any_category = True

            pretty_name = self._format_category_name(raw_category_name)

            elements.append(
                self.create_normal_text(f"{cfg.QA_CATEGORY_BULLET_PREFIX}{pretty_name}")
            )
            elements.append(Spacer(1, cfg.QA_CATEGORY_SPACER_HEIGHT))

            elements.append(self._build_category_table(table_data))

            elements.append(
                Spacer(1, cfg.QA_AFTER_CATEGORY_TABLE_SPACER_HEIGHT)
            )

        return rendered_any_category

    def _process_severities(self, elements, severity_to_categories):

        for severity_label in cfg.QA_SEVERITY_ORDER:

            categories = severity_to_categories.get(severity_label)

            if not categories or not isinstance(categories, dict):
                continue

            # Check if this severity actually has any non-empty checks
            has_any_checks = False
            for checks in categories.values():
                for check in checks or []:
                    if isinstance(check, dict) and (check.get(cfg.QA_CHECK_DATA_KEY) or []):
                        has_any_checks = True
                        break
                if has_any_checks:
                    break

            if not has_any_checks:
                continue

            elements.append(
                self.create_heading(cfg.QA_DEFAULT_SEVERITY_HEADING_LEVEL, severity_label)
            )
            elements.append(Spacer(1, cfg.QA_SEVERITY_SPACER_HEIGHT))

            self._process_categories(elements, categories)

    # Main PDF generation

    def generate_pdf_report(self, data: list) -> bytes:

        logger.info(cfg.QA_LOG_INFO_REPORT_START)

        self._validate_data(data)

        buffer = BytesIO()

        try:

            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                leftMargin=cfg.QA_REPORT_LEFT_MARGIN,
                rightMargin=cfg.QA_REPORT_RIGHT_MARGIN,
                topMargin=cfg.QA_REPORT_TOP_MARGIN,
                bottomMargin=cfg.QA_REPORT_BOTTOM_MARGIN,
            )

            elements = []

            severity_to_categories = self._aggregate_severity_to_categories(data)

            self._process_severities(elements, severity_to_categories)

            doc.build(
                elements,
                onFirstPage=self._draw_header,
                onLaterPages=self._draw_header,
            )

            pdf_binary = buffer.getvalue()

            logger.info(cfg.QA_LOG_INFO_REPORT_COMPLETE)

            return pdf_binary

        except Exception as error:

            logger.error(cfg.QA_LOG_ERROR_REPORT, error)

            raise

        finally:

            buffer.close()