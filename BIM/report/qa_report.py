from io import BytesIO
from copy import copy
from collections import OrderedDict
from datetime import datetime

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    ListFlowable,
    Table,
    TableStyle,
)
from reportlab.graphics.shapes import Drawing, Rect, Circle, Wedge, String, Line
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
        self.compliance_font_name = self._register_compliance_font()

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

        self.compliance_text_style = copy(self.styles[cfg.QA_STYLE_BODY_TEXT])
        self.compliance_text_style.fontName = self.compliance_font_name
        self.compliance_text_style.fontSize = cfg.QA_COMPLIANCE_FONT_SIZE
        self.compliance_text_style.leading = max(
            cfg.QA_COMPLIANCE_FONT_SIZE + 2, self.compliance_text_style.leading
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

    def _register_compliance_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_COMPLIANCE_FONT_NAME, cfg.QA_COMPLIANCE_FONT_TTF)
            )
            return cfg.QA_COMPLIANCE_FONT_NAME
        except Exception as error:
            logger.warning(cfg.QA_LOG_WARNING_COMPLIANCE_FONT_REGISTRATION, error)
            return cfg.QA_COMPLIANCE_FONT_FALLBACK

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
        formatted_date = datetime.now().strftime(cfg.QA_HEADER_DATE_FORMAT)
        canvas.drawRightString(
            page_width - cfg.QA_HEADER_DATE_RIGHT_PADDING,
            labels_y,
            f"{cfg.QA_HEADER_LABEL_DATE} {formatted_date}",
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

    # Compliance section

    def _calculate_percent(self, numerator: int, denominator: int) -> float:
        if denominator <= 0:
            return 0.0
        return (numerator / denominator) * cfg.QA_PERCENT_SCALE

    def _format_percent(self, percent_value: float) -> str:
        return (
            f"{round(percent_value, cfg.QA_PERCENT_DECIMALS):.0f}"
            f"{cfg.QA_PERCENT_SUFFIX}"
        )

    def _format_compliance_category_name(self, raw_category_name: str) -> str:
        return str(raw_category_name).replace(
            cfg.QA_COMPLIANCE_CATEGORY_SEPARATOR_OLD,
            cfg.QA_COMPLIANCE_CATEGORY_SEPARATOR_NEW,
        ).upper()

    def _collect_compliance_stats(self, severity_to_categories: dict):
        category_stats = OrderedDict()
        passed_total = 0
        checks_total = 0

        for severity_label in cfg.QA_SEVERITY_ORDER:
            categories = severity_to_categories.get(severity_label)
            if not isinstance(categories, dict):
                continue

            for raw_category_name, checks in categories.items():
                if raw_category_name not in category_stats:
                    category_stats[raw_category_name] = {"passed": 0, "total": 0}

                for check in checks or []:
                    if not isinstance(check, dict):
                        continue

                    category_stats[raw_category_name]["total"] += 1
                    checks_total += 1

                    if bool(check.get(cfg.QA_CHECK_IS_SUCCESSFUL_KEY)):
                        category_stats[raw_category_name]["passed"] += 1
                        passed_total += 1

        return category_stats, passed_total, checks_total

    def _build_progress_bar_drawing(self, percent_value: float) -> Drawing:
        progress_width = cfg.QA_COMPLIANCE_PROGRESS_WIDTH
        progress_height = cfg.QA_COMPLIANCE_PROGRESS_HEIGHT
        progress_x = cfg.QA_COMPLIANCE_PROGRESS_X_OFFSET
        text_gap = cfg.QA_COMPLIANCE_PROGRESS_TEXT_GAP
        text_size = cfg.QA_COMPLIANCE_PROGRESS_TEXT_SIZE
        text_width = cfg.QA_COMPLIANCE_PROGRESS_TEXT_WIDTH

        drawing = Drawing(progress_x + progress_width + text_gap + text_width, progress_height)
        bar_y = progress_height / 2

        drawing.add(
            Line(
                progress_x,
                bar_y,
                progress_x + progress_width,
                bar_y,
                strokeColor=cfg.QA_COMPLIANCE_RED,
                strokeWidth=progress_height,
                strokeLineCap=1,
            )
        )

        completed_width = (percent_value / cfg.QA_PERCENT_SCALE) * progress_width
        if completed_width > 0:
            drawing.add(
                Line(
                    progress_x,
                    bar_y,
                    progress_x + completed_width,
                    bar_y,
                    strokeColor=cfg.QA_COMPLIANCE_GREEN,
                    strokeWidth=progress_height,
                    strokeLineCap=1,
                )
            )

        drawing.add(
            Rect(
                progress_x,
                0,
                progress_width,
                progress_height,
                fillColor=None,
                strokeColor=cfg.QA_COMPLIANCE_DIVIDER_COLOR,
                strokeWidth=cfg.QA_COMPLIANCE_PROGRESS_BORDER_WIDTH,
            )
        )

        percent_text_color = (
            cfg.QA_COMPLIANCE_GREEN
            if percent_value >= cfg.QA_PROGRESS_COMPLETE_THRESHOLD
            else cfg.QA_COMPLIANCE_RED
        )

        drawing.add(
            String(
                progress_x + progress_width + text_gap,
                0,
                self._format_percent(percent_value),
                fontName=self.compliance_font_name,
                fontSize=text_size,
                fillColor=percent_text_color,
            )
        )

        return drawing

    def _build_model_ring_drawing(self, model_percent_value: float) -> Drawing:
        ring_size = cfg.QA_COMPLIANCE_RING_SIZE
        ring_thickness = cfg.QA_COMPLIANCE_RING_THICKNESS
        radius = ring_size / 2
        inner_radius = radius - ring_thickness
        center = radius

        drawing = Drawing(ring_size, ring_size)

        drawing.add(
            Circle(
                center,
                center,
                radius,
                fillColor=cfg.QA_COMPLIANCE_RED,
                strokeColor=None,
            )
        )

        end_angle = 90 - ((model_percent_value / cfg.QA_PERCENT_SCALE) * 360)
        drawing.add(
            Wedge(
                center,
                center,
                radius,
                90,
                end_angle,
                fillColor=cfg.QA_COMPLIANCE_GREEN,
                strokeColor=None,
            )
        )

        drawing.add(
            Circle(
                center,
                center,
                inner_radius,
                fillColor=cfg.QA_COMPLIANCE_WHITE,
                strokeColor=None,
            )
        )

        remaining_percent_value = cfg.QA_PERCENT_SCALE - model_percent_value
        drawing.add(
            String(
                center,
                center - cfg.QA_COMPLIANCE_RING_TEXT_Y_OFFSET,
                self._format_percent(remaining_percent_value),
                textAnchor="middle",
                fontName=self.compliance_font_name,
                fontSize=cfg.QA_COMPLIANCE_RING_TEXT_SIZE,
                fillColor=cfg.QA_COMPLIANCE_RED,
            )
        )

        return drawing

    def _build_compliance_section_table(self, category_stats, model_percent_value: float) -> Table:
        rows = []

        for raw_category_name, stats in category_stats.items():
            if stats["total"] <= 0:
                continue

            category_percent = self._calculate_percent(stats["passed"], stats["total"])
            rows.append(
                [
                    Paragraph(
                        self._format_compliance_category_name(raw_category_name),
                        self.compliance_text_style,
                    ),
                    self._build_progress_bar_drawing(category_percent),
                    cfg.QA_EMPTY_STRING,
                ]
            )

        if not rows:
            rows = [[cfg.QA_EMPTY_STRING, cfg.QA_EMPTY_STRING, cfg.QA_EMPTY_STRING]]

        rows[0][2] = self._build_model_ring_drawing(model_percent_value)

        table = Table(rows, colWidths=list(cfg.QA_COMPLIANCE_TABLE_COL_WIDTHS))

        table_style = [
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                cfg.QA_COMPLIANCE_TABLE_CELL_LEFT_PADDING,
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                cfg.QA_COMPLIANCE_TABLE_CELL_RIGHT_PADDING,
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                cfg.QA_COMPLIANCE_TABLE_CELL_TOP_PADDING,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                cfg.QA_COMPLIANCE_TABLE_CELL_BOTTOM_PADDING,
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),
            (
                "LINEAFTER",
                (1, 0),
                (1, -1),
                cfg.QA_COMPLIANCE_VERTICAL_DIVIDER_WIDTH,
                cfg.QA_COMPLIANCE_VERTICAL_DIVIDER_COLOR,
            ),
            (
                "SPAN",
                (2, 0),
                (2, -1),
            ),
        ]

        table.setStyle(TableStyle(table_style))
        return table

    def _build_compliance_labels_table(self) -> Table:
        labels_table = Table(
            [[cfg.QA_COMPLIANCE_CATEGORY_LABEL, cfg.QA_EMPTY_STRING, cfg.QA_COMPLIANCE_MODEL_LABEL]],
            colWidths=list(cfg.QA_COMPLIANCE_TABLE_COL_WIDTHS),
        )
        labels_table.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ("FONTNAME", (0, 0), (-1, -1), self.compliance_font_name),
                    ("FONTSIZE", (0, 0), (-1, -1), cfg.QA_COMPLIANCE_LABEL_FONT_SIZE),
                    ("ALIGN", (0, 0), (0, 0), "LEFT"),
                    ("ALIGN", (2, 0), (2, 0), "RIGHT"),
                ]
            )
        )
        return labels_table

    def _build_compliance_horizontal_divider(self) -> Drawing:
        total_width = sum(cfg.QA_COMPLIANCE_TABLE_COL_WIDTHS)
        inset = cfg.QA_COMPLIANCE_HORIZONTAL_DIVIDER_SIDE_INSET
        drawing = Drawing(total_width, cfg.QA_COMPLIANCE_HORIZONTAL_DIVIDER_HEIGHT)
        y = cfg.QA_COMPLIANCE_HORIZONTAL_DIVIDER_HEIGHT / 2
        drawing.add(
            Line(
                inset,
                y,
                total_width - inset,
                y,
                strokeColor=cfg.QA_COMPLIANCE_HORIZONTAL_DIVIDER_COLOR,
                strokeWidth=cfg.QA_COMPLIANCE_HORIZONTAL_DIVIDER_WIDTH,
            )
        )
        return drawing

    def _append_compliance_section(self, elements, severity_to_categories):
        if not cfg.QA_COMPLIANCE_SECTION_ENABLED:
            return

        category_stats, passed_total, checks_total = self._collect_compliance_stats(
            severity_to_categories
        )
        model_percent_value = self._calculate_percent(passed_total, checks_total)

        elements.append(Spacer(1, cfg.QA_COMPLIANCE_SECTION_SPACER_BEFORE))
        elements.append(
            self._build_compliance_section_table(category_stats, model_percent_value)
        )
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_LABELS_SPACER))
        elements.append(self._build_compliance_labels_table())
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_LABELS_TO_DIVIDER_SPACER))
        elements.append(self._build_compliance_horizontal_divider())
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_SECTION_SPACER_AFTER))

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

            self._append_compliance_section(elements, severity_to_categories)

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