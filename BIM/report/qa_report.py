from io import BytesIO
from copy import copy
from collections import OrderedDict
from datetime import datetime
import math
import os

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    ListFlowable,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.graphics.shapes import Drawing, Rect, Circle, Wedge, String, Line, Polygon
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

    def __init__(self, context: dict | None = None):
        """Initialize fonts and reusable paragraph styles for the report."""
        self.font_name = self._register_arial_black_font()
        self.compliance_font_name = self._register_compliance_font()
        self.context = self._normalize_context(context)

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

    #Register the primary title font and return a safe fallback when needed.
    def _register_arial_black_font(self) -> str:
        try:
            pdfmetrics.registerFont(
                TTFont(cfg.QA_FONT_PRIMARY_NAME, cfg.QA_FONT_PRIMARY_TTF)
            )
            return cfg.QA_FONT_PRIMARY_NAME
        except Exception as error:
            logger.warning(cfg.QA_LOG_WARNING_FONT_REGISTRATION, error)
            return cfg.QA_FONT_FALLBACK_NAME

    #Register the compliance/report body font and return fallback on failure.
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

    #Convert raw category keys into display-friendly title case labels.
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

            issue_type = str(check.get(cfg.QA_CHECK_ISSUE_TYPE_KEY, cfg.QA_EMPTY_STRING))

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
        canvas.setFont(self.font_name, cfg.QA_HEADER_VALUE_FONT_SIZE)
        canvas.drawString(
            cfg.QA_HEADER_VALUE_PROJECT_X,
            labels_y,
            str(self.context.get(cfg.QA_CTX_PROJECT_KEY, cfg.QA_EMPTY_STRING)),
        )
        canvas.drawString(
            cfg.QA_HEADER_VALUE_VERSION_X,
            labels_y,
            str(self.context.get(cfg.QA_CTX_VERSION_KEY, cfg.QA_EMPTY_STRING)),
        )
        canvas.drawString(
            cfg.QA_HEADER_VALUE_PHASE_X,
            labels_y,
            self.get_phase_meaning(
                str(self.context.get(cfg.QA_CTX_PHASE_KEY, cfg.QA_EMPTY_STRING))
            ),
        )
        formatted_date = datetime.now().strftime(cfg.QA_HEADER_DATE_FORMAT)
        canvas.drawRightString(
            page_width - cfg.QA_HEADER_DATE_RIGHT_PADDING,
            labels_y,
            f"{cfg.QA_HEADER_LABEL_DATE} {formatted_date}",
        )

    def _normalize_context(self, context: dict | None) -> dict:
        ctx = dict(context or {})
        ctx.setdefault(cfg.QA_CTX_PROJECT_KEY, cfg.QA_EMPTY_STRING)
        ctx.setdefault(cfg.QA_CTX_VERSION_KEY, cfg.QA_EMPTY_STRING)
        ctx.setdefault(cfg.QA_CTX_PHASE_KEY, cfg.QA_EMPTY_STRING)
        ctx.setdefault(cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY, None)
        ctx[cfg.QA_CTX_PHASE_KEY] = self.get_phase_meaning(
            str(ctx.get(cfg.QA_CTX_PHASE_KEY, cfg.QA_EMPTY_STRING))
        )
        return ctx

    def _infer_context_from_path(self, path: str) -> dict:
        filename = os.path.basename(path or "")
        if not filename:
            return {}
        stem = filename.rsplit(".", 1)[0]
        parts = stem.split("_")
        phase = ""
        for part in parts:
            normalized_part = str(part).strip().upper()
            if normalized_part in cfg.IFC_PHASES:
                phase = normalized_part
                break

        if not phase and len(parts) > 1:
            phase = str(parts[1]).strip().upper()

        version = ""
        for p in reversed(parts):
            if p.lower().startswith("v") and p[1:].isdigit():
                version = p
                break
        return {
            cfg.QA_CTX_PROJECT_KEY: stem,
            cfg.QA_CTX_VERSION_KEY: version,
            cfg.QA_CTX_PHASE_KEY: phase,
        }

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

        decimals = max(0, int(cfg.QA_PERCENT_DECIMALS))
        scale = 10 ** decimals
        truncated = math.floor(percent_value * scale) / scale
        return f"{truncated:.{decimals}f}{cfg.QA_PERCENT_SUFFIX}"
        #Normalize multiple truthy/falsy representations to a boolean success flag.

    def _format_percent_ceil(self, percent_value: float) -> str:

        decimals = max(0, int(cfg.QA_PERCENT_DECIMALS))
        scale = 10 ** decimals
        ceiled = math.ceil(percent_value * scale) / scale
        return f"{ceiled:.{decimals}f}{cfg.QA_PERCENT_SUFFIX}"

    def _is_check_successful(self, check: dict) -> bool:

        raw_value = check.get(cfg.QA_CHECK_IS_SUCCESSFUL_KEY)
        if isinstance(raw_value, bool):
            return raw_value
        if isinstance(raw_value, (int, float)):
            return raw_value != 0
        if isinstance(raw_value, str):
            return raw_value.strip().lower() in {"true", "1", "yes", "y", "pass", "passed"}
        return bool(raw_value)

    #Format compliance category text in uppercase with configured separators.
    def _format_compliance_category_name(self, raw_category_name: str) -> str:
    
        return str(raw_category_name).replace(
            cfg.QA_COMPLIANCE_CATEGORY_SEPARATOR_OLD,
            cfg.QA_COMPLIANCE_CATEGORY_SEPARATOR_NEW,
        ).upper()

    def _collect_compliance_stats(self, severity_to_categories: dict):
        category_stats = OrderedDict()
        model_failed_total = 0

        for _, failed_categories in self._collect_failed_checks_by_severity(severity_to_categories):
            for raw_category_name, checks in failed_categories.items():
                category_failed_total = category_stats.setdefault(raw_category_name, 0)
                for check in checks:
                    failed_count = len(check.get(cfg.QA_CHECK_DATA_KEY) or [])
                    category_failed_total += failed_count
                    model_failed_total += failed_count
                category_stats[raw_category_name] = category_failed_total

        normalized_category_stats = OrderedDict(
            (raw_category_name, {cfg.QA_STATS_FAILED_KEY: failed_total})
            for raw_category_name, failed_total in category_stats.items()
        )

        return normalized_category_stats, model_failed_total

    def _calculate_cumulative_category_compliance(self, category_stats: dict, total_element_count: int) -> float:
        logger.info(
            "%s.%s called with args=%s",
            "QAReport",
            "_calculate_cumulative_category_compliance",
            {
                "category_count": len(category_stats) if isinstance(category_stats, dict) else None,
                "total_element_count": total_element_count,
            },
        )
        try:
            if total_element_count <= 0:
                return 0.0

            ordered_categories = list(cfg.QA_COMPLIANCE_CATEGORY_ORDER)
            if isinstance(category_stats, dict):
                for raw_category_name in category_stats.keys():
                    if raw_category_name not in ordered_categories:
                        ordered_categories.append(raw_category_name)

            if not ordered_categories:
                return 0.0

            total_passed_percent = 0.0
            for raw_category_name in ordered_categories:
                stats = category_stats.get(raw_category_name, {}) if isinstance(category_stats, dict) else {}
                failed_count = stats.get(cfg.QA_STATS_FAILED_KEY, 0)
                failed_percent = self._calculate_percent(failed_count, total_element_count)
                passed_percent = max(0.0, cfg.QA_PERCENT_SCALE - failed_percent)
                total_passed_percent += passed_percent

            return total_passed_percent / len(ordered_categories)
        except Exception as error:
            logger.exception("Error calculating cumulative category compliance: %s", error)
            return 0.0

    def _element_key(self, element: dict) -> str:

        global_id = str(element.get(cfg.QA_GLOBAL_ID_KEY, cfg.QA_EMPTY_STRING)).strip()
        if global_id:
            return f"gid:{global_id}"

        element_id = str(element.get(cfg.QA_ELEMENT_ID_KEY, cfg.QA_EMPTY_STRING)).strip()
        if element_id:
            return f"eid:{element_id}"

        return cfg.QA_EMPTY_STRING

    #Draw the full red progress track line.
    def _add_progress_bar_track(self, drawing: Drawing, x: float, y: float, w: float, h: float, color):

        drawing.add(
            Line(x, y, x + w, y, strokeColor=color, strokeWidth=h, strokeLineCap=1)
        )

    #Draw the green completed segment over the progress track.
    def _add_progress_bar_fill(self, drawing: Drawing, x: float, y: float, w: float, h: float, percent: float, color):
        
        completed = (percent / cfg.QA_PERCENT_SCALE) * w
        if completed > 0:
            drawing.add(
                Line(x, y, x + completed, y, strokeColor=color, strokeWidth=h, strokeLineCap=1)
            )

    def _add_progress_bar_border(self, drawing: Drawing, x: float, w: float, h: float, border_width: float):
        drawing.add(
            Rect(x, 0, w, h, fillColor=None, strokeColor=cfg.QA_COMPLIANCE_DIVIDER_COLOR, strokeWidth=border_width)
        )

    def _add_progress_bar_text(self, drawing: Drawing, x: float, text: str, font_size: float, color):

        drawing.add(
            String(x, 0, text, fontName=self.compliance_font_name, fontSize=font_size, fillColor=color)
        )

    #Build compliance section progress bar drawing with percent text.
    def _build_progress_bar_drawing(self, percent_value: float, fill_color=None, track_color=None, text_color=None) -> Drawing:
        
        w = cfg.QA_COMPLIANCE_PROGRESS_WIDTH
        h = cfg.QA_COMPLIANCE_PROGRESS_HEIGHT
        x = cfg.QA_COMPLIANCE_PROGRESS_X_OFFSET
        gap = cfg.QA_COMPLIANCE_PROGRESS_TEXT_GAP
        text_w = cfg.QA_COMPLIANCE_PROGRESS_TEXT_WIDTH
        drawing = Drawing(x + w + gap + text_w, h)
        bar_y = h / 2
        fill_color = fill_color or cfg.QA_COMPLIANCE_RED
        track_color = track_color or cfg.QA_COMPLIANCE_GREEN
        text_color = text_color or (cfg.QA_COMPLIANCE_GREEN if percent_value <= 0 else cfg.QA_COMPLIANCE_RED)
        self._add_progress_bar_track(drawing, x, bar_y, w, h, track_color)
        self._add_progress_bar_fill(drawing, x, bar_y, w, h, percent_value, fill_color)
        self._add_progress_bar_border(drawing, x, w, h, cfg.QA_COMPLIANCE_PROGRESS_BORDER_WIDTH)
        self._add_progress_bar_text(drawing, x + w + gap, self._format_percent(percent_value), cfg.QA_COMPLIANCE_PROGRESS_TEXT_SIZE, text_color)
        return drawing
    #Build results section metric bar with trailing count text.
    def _build_metric_progress_bar_drawing(self, percent_value: float, trailing_text: str, fill_color=None, track_color=None, text_color=None) -> Drawing:
        
        w = cfg.QA_RESULTS_PROGRESS_WIDTH
        h = cfg.QA_RESULTS_PROGRESS_HEIGHT
        x = cfg.QA_RESULTS_PROGRESS_X_OFFSET
        gap = cfg.QA_RESULTS_PROGRESS_TEXT_GAP
        text_w = cfg.QA_RESULTS_PROGRESS_TEXT_WIDTH
        drawing = Drawing(x + w + gap + text_w, h)
        bar_y = h / 2
        fill_color = fill_color or cfg.QA_COMPLIANCE_RED
        track_color = track_color or cfg.QA_COMPLIANCE_GREEN
        text_color = text_color or cfg.QA_COMPLIANCE_RED
        self._add_progress_bar_track(drawing, x, bar_y, w, h, track_color)
        self._add_progress_bar_fill(drawing, x, bar_y, w, h, percent_value, fill_color)
        self._add_progress_bar_border(drawing, x, w, h, cfg.QA_RESULTS_PROGRESS_BORDER_WIDTH)
        self._add_progress_bar_text(drawing, x + w + gap, str(trailing_text), cfg.QA_RESULTS_VALUE_FONT_SIZE, text_color)
        return drawing

    def _add_clockwise_segment(self, drawing: Drawing, center: float, radius: float, segment_percent: float, fill_color):
        
        clamped_percent = max(0, min(cfg.QA_PERCENT_SCALE, segment_percent))
        if clamped_percent <= 0:
            return

        segment_angle = (clamped_percent / cfg.QA_PERCENT_SCALE) * 360
        if segment_angle >= 360:
            drawing.add(
                Circle(
                    center,
                    center,
                    radius,
                    fillColor=fill_color,
                    strokeColor=None,
                )
            )
            return

        start_angle = 90 - segment_angle
        if start_angle >= 0:
            drawing.add(
                Wedge(
                    center,
                    center,
                    radius,
                    start_angle,
                    90,
                    fillColor=fill_color,
                    strokeColor=None,
                )
            )
            return

        drawing.add(
            Wedge(
                center,
                center,
                radius,
                0,
                90,
                fillColor=fill_color,
                strokeColor=None,
            )
        )
        drawing.add(
            Wedge(
                center,
                center,
                radius,
                360 + start_angle,
                360,
                fillColor=fill_color,
                strokeColor=None,
            )
        )

    #Build the compliance model donut ring with remaining percent text.
    def _build_model_ring_drawing(self, model_percent_value: float) -> Drawing:
        
        ring_size = cfg.QA_COMPLIANCE_RING_SIZE
        ring_thickness = cfg.QA_COMPLIANCE_RING_THICKNESS
        radius = ring_size / 2
        inner_radius = radius - ring_thickness
        center = radius
        passed_percent_value = max(0, min(cfg.QA_PERCENT_SCALE, model_percent_value))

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

        if passed_percent_value > 0:
            self._add_clockwise_segment(drawing, center, radius, passed_percent_value, cfg.QA_COMPLIANCE_GREEN)

        drawing.add(
            Circle(
                center,
                center,
                inner_radius,
                fillColor=cfg.QA_COMPLIANCE_WHITE,
                strokeColor=None,
            )
        )

        drawing.add(
            String(
                center,
                center - cfg.QA_COMPLIANCE_RING_TEXT_Y_OFFSET,
                self._format_percent(passed_percent_value),
                textAnchor="middle",
                fontName=self.compliance_font_name,
                fontSize=cfg.QA_COMPLIANCE_RING_TEXT_SIZE,
                fillColor=(
                    cfg.QA_COMPLIANCE_GREEN
                    if passed_percent_value >= cfg.QA_PROGRESS_COMPLETE_THRESHOLD
                    else cfg.QA_COMPLIANCE_RED
                ),
            )
        )

        return drawing

    #Build a simple arrow composed of a line and triangular head.
    def _build_arrow(self, x1, y1, x2, y2, color) -> list:
        
        head_size = cfg.QA_RESULTS_ARROW_HEAD_SIZE
        return [
            Line(
                x1,
                y1,
                x2,
                y2,
                strokeColor=color,
                strokeWidth=cfg.QA_RESULTS_ARROW_LINE_WIDTH,
            ),
            Polygon(
                [
                    x2,
                    y2,
                    x2 - head_size,
                    y2 + head_size / 2,
                    x2 - head_size,
                    y2 - head_size / 2,
                ],
                fillColor=color,
                strokeColor=color,
            ),
        ]

    #Return x,y coordinates on a donut ring for a given angle and scale.
    def _point_on_donut(self, center: float, radius: float, angle_deg: float, scale: float = None):
        
        if scale is None:
            scale = cfg.QA_RESULTS_DONUT_LABEL_RING_SCALE
        radians = math.radians(angle_deg)
        return (
            center + (radius * scale * math.cos(radians)),
            center + (radius * scale * math.sin(radians)),
        )
    #Compute label anchors and readable text angles for donut labels.
    def _donut_compute_anchors(self, passed_pct: float, failed_pct: float, center: float, radius: float, inner_radius: float):
        
        failed_angle = (failed_pct / cfg.QA_PERCENT_SCALE) * 360
        failed_anchor_angle = 90 - (failed_angle / 2)
        passed_anchor_angle = (failed_anchor_angle + 180) % 360
        if failed_pct <= 0:
            failed_anchor_angle = 90
            passed_anchor_angle = 330
        elif passed_pct <= 0:
            passed_anchor_angle = 270
        text_ring_scale = (radius + inner_radius) / (2 * radius)
        px, py = self._point_on_donut(center, radius, passed_anchor_angle, text_ring_scale)
        fx, fy = self._point_on_donut(center, radius, failed_anchor_angle, text_ring_scale)
        passed_text_angle = passed_anchor_angle - 90
        if passed_text_angle > 90:
            passed_text_angle -= 180
        elif passed_text_angle < -90:
            passed_text_angle += 180
        failed_text_angle = failed_anchor_angle - 90
        if failed_text_angle > 90:
            failed_text_angle -= 180
        elif failed_text_angle < -90:
            failed_text_angle += 180
        return px, py, fx, fy, passed_text_angle, failed_text_angle
    #Draw the donut base ring and failed segment overlay.
    def _donut_draw_ring(self, drawing: Drawing, center: float, radius: float, inner_radius: float, failed_pct: float):
       
        drawing.add(Circle(center, center, radius, fillColor=cfg.QA_COMPLIANCE_GREEN, strokeColor=None))
        if failed_pct > 0:
            self._add_clockwise_segment(drawing, center, radius, failed_pct, cfg.QA_COMPLIANCE_RED)
        drawing.add(Circle(center, center, inner_radius, fillColor=cfg.QA_COMPLIANCE_WHITE, strokeColor=None))
    #Draw in-ring pass/fail labels on the donut chart.
    def _donut_draw_labels(self, drawing: Drawing, passed_pct: float, failed_pct: float, px: float, py: float, fx: float, fy: float, pa: float, fa: float):
        
        label_y_offset = cfg.QA_RESULTS_DONUT_LABEL_Y_OFFSET
        drawing.add(
            String(px, py - label_y_offset, f"{cfg.QA_RESULTS_PASSED_LABEL} {self._format_percent(passed_pct)}",
                   textAnchor="middle", angle=pa, fontName=self.compliance_font_name,
                   fontSize=cfg.QA_RESULTS_ARROW_TEXT_SIZE, fillColor=cfg.QA_COMPLIANCE_WHITE)
        )
        if failed_pct > 0:
            drawing.add(
                String(fx, fy - label_y_offset, f"{cfg.QA_RESULTS_FAILED_LABEL} {self._format_percent_ceil(failed_pct)}",
                       textAnchor="middle", angle=fa, fontName=self.compliance_font_name,
                       fontSize=cfg.QA_RESULTS_ARROW_TEXT_SIZE, fillColor=cfg.QA_COMPLIANCE_WHITE)
            )
    #Build the results donut drawing with computed anchors and labels.
    def _build_results_donut_drawing(self, passed_percent: float, failed_percent: float) -> Drawing:
        
        donut_size = cfg.QA_RESULTS_DONUT_SIZE
        radius = donut_size / 2
        center = radius
        inner_radius = radius - cfg.QA_RESULTS_DONUT_THICKNESS
        passed_pct = max(0, min(cfg.QA_PERCENT_SCALE, passed_percent))
        failed_pct = max(0, min(cfg.QA_PERCENT_SCALE, failed_percent))
        drawing = Drawing(donut_size, donut_size)
        px, py, fx, fy, pa, fa = self._donut_compute_anchors(passed_pct, failed_pct, center, radius, inner_radius)
        self._donut_draw_ring(drawing, center, radius, inner_radius, failed_pct)
        self._donut_draw_labels(drawing, passed_pct, failed_pct, px, py, fx, fy, pa, fa)
        return drawing
    #Collect pass/fail totals and failed element counts by severity.
    def _collect_results_distribution_stats(self, severity_to_categories: dict):
        
        passed_total = 0
        failed_total = 0
        severity_counts = OrderedDict(
            (severity_label, 0) for severity_label in cfg.QA_RESULTS_SEVERITY_ORDER
        )

        for categories in severity_to_categories.values():
            if not isinstance(categories, dict):
                continue
            for checks in categories.values():
                for check in checks or []:
                    if isinstance(check, dict) and self._is_check_successful(check):
                        passed_total += 1

        for severity_label, failed_categories in self._collect_failed_checks_by_severity(severity_to_categories):
            severity_failed_total = 0
            for checks in failed_categories.values():
                for check in checks:
                    severity_failed_total += len(check.get(cfg.QA_CHECK_DATA_KEY) or [])

            severity_counts[severity_label] = severity_failed_total
            failed_total += severity_failed_total

        return passed_total, failed_total, severity_counts
    #Build rows for the results summary list table.
    def _collect_results_table_rows(self, severity_to_categories: dict):
        
        rows = []
        check_id = 1

        for severity_label in cfg.QA_RESULTS_SEVERITY_ORDER:
            categories = severity_to_categories.get(severity_label)
            if not isinstance(categories, dict):
                continue

            for checks in categories.values():
                for check in checks or []:
                    if not isinstance(check, dict):
                        continue

                    result_text = (
                        cfg.QA_RESULTS_RESULT_PASS
                        if self._is_check_successful(check)
                        else cfg.QA_RESULTS_RESULT_FAIL
                    )
                    element_count = (
                        0
                        if result_text == cfg.QA_RESULTS_RESULT_PASS
                        else len(self._filter_reportable_failed_elements(check))
                    )
                    issue_type = str(
                        check.get(cfg.QA_CHECK_ISSUE_TYPE_KEY, cfg.QA_EMPTY_STRING)
                    )
                    issue_type = cfg.QA_RESULTS_LIST_CHECK_NAME_OVERRIDES.get(
                        check_id, issue_type
                    )

                    rows.append(
                        [
                            str(check_id),
                            issue_type,
                            str(check.get(cfg.QA_CHECK_SEVERITY_KEY, cfg.QA_EMPTY_STRING)),
                            result_text,
                            str(element_count),
                        ]
                    )
                    check_id += 1

        return rows

    def _filter_reportable_failed_elements(self, check: dict) -> list[dict]:

        filtered_data = []
        seen_keys: set[str] = set()
        for element in check.get(cfg.QA_CHECK_DATA_KEY) or []:
            if not isinstance(element, dict):
                continue

            element_name = str(element.get(cfg.QA_ELEMENT_NAME_KEY, "") or "")
            if "curtain wall" in element_name.lower():
                continue

            element_key = self._element_key(element)
            if element_key and element_key in seen_keys:
                continue

            if element_key:
                seen_keys.add(element_key)

            filtered_data.append(element)

        return filtered_data

    def _collect_failed_checks_by_severity(self, severity_to_categories: dict) -> list[tuple[str, dict[str, list]]]:

        failed_by_severity: list[tuple[str, dict[str, list]]] = []

        for severity_label in cfg.QA_SEVERITY_ORDER:
            categories = severity_to_categories.get(severity_label)
            if not categories or not isinstance(categories, dict):
                continue

            failed_categories: dict[str, list] = {}
            for raw_category_name, checks in categories.items():
                failed_checks = []
                for check in checks or []:
                    if not isinstance(check, dict):
                        continue
                    if self._is_check_successful(check):
                        continue

                    filtered_data = self._filter_reportable_failed_elements(check)
                    if not filtered_data:
                        continue

                    filtered_check = copy(check)
                    filtered_check[cfg.QA_CHECK_DATA_KEY] = filtered_data
                    failed_checks.append(filtered_check)

                if failed_checks:
                    failed_categories[raw_category_name] = failed_checks

            if failed_categories:
                failed_by_severity.append((severity_label, failed_categories))

        return failed_by_severity

    def _collect_failed_validation_reasons(self, severity_to_categories: dict, severities: tuple[str, ...]):
        
        reasons = []

        for severity_label in severities:
            categories = severity_to_categories.get(severity_label)
            if not isinstance(categories, dict):
                continue

            for checks in categories.values():
                for check in checks or []:
                    if not isinstance(check, dict):
                        continue
                    if self._is_check_successful(check):
                        continue

                    reason = str(
                        check.get(cfg.QA_CHECK_ISSUE_TYPE_KEY, cfg.QA_EMPTY_STRING)
                    ).strip()
                    if not reason:
                        reason = cfg.QA_RESULTS_FAILED_STATUS_EMPTY_REASON
                    reasons.append(f'Failed "{reason}" checks')

        unique_reasons = []
        for reason in reasons:
            if reason not in unique_reasons:
                unique_reasons.append(reason)
        return unique_reasons

    def _collect_total_element_count(self, severity_to_categories: dict) -> int:
        # Rule: total elements must represent valid IFC-class model elements,
        # independent of pass/fail, and must not be 0.
        ctx_count = self.context.get(cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY)
        if isinstance(ctx_count, int) and ctx_count > 0:
            return ctx_count

        def _normalize_ifc_type(value: object) -> str:
            try:
                normalizer = getattr(cfg, "normalize_ifc_class", None)
                if callable(normalizer):
                    return str(normalizer(value) or "").strip()
            except Exception:
                pass
            return str(value or "").strip()

        def _is_countable_ifc_class(ifc_type: str) -> bool:
            if not ifc_type or not str(ifc_type).startswith("Ifc"):
                return False
            excluded = {"IfcCurtainWall", cfg.IFC_CLASS_GRID, "IfcRailing"}
            if ifc_type in excluded:
                return False
            try:
                supported_check = getattr(cfg, "is_supported_ifc_class", None)
                if callable(supported_check):
                    return bool(supported_check(ifc_type))
            except Exception:
                pass
            return True

        unique_keys: set[str] = set()
        element_to_global: dict[str, str] = {}
        records: list[tuple[str, str]] = []

        for categories in (severity_to_categories or {}).values():
            if not isinstance(categories, dict):
                continue

            for checks in categories.values():
                for check in checks or []:
                    if not isinstance(check, dict):
                        continue

                    for element in check.get(cfg.QA_CHECK_DATA_KEY) or []:
                        if not isinstance(element, dict):
                            continue

                        ifc_type = _normalize_ifc_type(
                            element.get("IFC Type")
                            or element.get("ifc_type")
                            or element.get("ifcType")
                            or element.get("ifc_class")
                        )
                        if not _is_countable_ifc_class(ifc_type):
                            continue

                        global_id = str(
                            element.get(cfg.QA_GLOBAL_ID_KEY, cfg.QA_EMPTY_STRING)
                        ).strip()
                        element_id = str(
                            element.get(cfg.QA_ELEMENT_ID_KEY, cfg.QA_EMPTY_STRING)
                        ).strip()

                        if global_id and element_id:
                            element_to_global[element_id] = global_id

                        records.append((global_id, element_id))

        for global_id, element_id in records:
            if global_id:
                unique_keys.add(f"gid:{global_id}")
                continue

            if element_id:
                mapped_global_id = element_to_global.get(element_id)
                if mapped_global_id:
                    unique_keys.add(f"gid:{mapped_global_id}")
                else:
                    unique_keys.add(f"eid:{element_id}")

        computed = len(unique_keys)
        if computed <= 0:
            logger.warning(
                "QAReport._collect_total_element_count computed 0; "
                "falling back to 1 to satisfy non-zero rule. context_total=%r",
                ctx_count,
            )
            return 1
        return computed

    def _failed_status_style(self):
        
        style = copy(self.compliance_text_style)
        style.fontName = self.compliance_font_name
        style.fontSize = cfg.QA_RESULTS_FAILED_STATUS_FONT_SIZE
        style.textColor = cfg.QA_RESULTS_FAILED_STATUS_TEXT_COLOR
        style.leading = max(cfg.QA_RESULTS_FAILED_STATUS_FONT_SIZE + 2, style.leading)
        return style

    def _status_content_html(
        self,
        title: str,
        note_or_reason_label: str,
        lines: list[str],
        total_element_count: int | None = None,
    ) -> str:
        
        body = " | ".join(f"• {r}" for r in lines) if lines else cfg.QA_EMPTY_STRING
        total_count_html = ""
        if isinstance(total_element_count, int) and total_element_count >= 0:
            total_count_html = (
                f"<br/><b>{cfg.QA_RESULTS_TOTAL_ELEMENTS_LABEL}:</b> "
                f"{cfg.QA_RESULTS_TOTAL_ELEMENTS_VALUE_FORMAT.format(count=total_element_count)}"
            )

        return (
            f"<b>{title}</b><br/>"
            f"<b>{note_or_reason_label}:</b> {body}"
            f"{total_count_html}"
        )

    def _failed_status_inner_table_style(self) -> list:
        
        return cfg.QA_RESULTS_FAILED_STATUS_INNER_TABLE_STYLE

    def _failed_status_outer_table_style(self) -> list:
        
        return cfg.QA_RESULTS_FAILED_STATUS_OUTER_TABLE_STYLE

    def _with_compliance_font(self, style_rules: list) -> list:
        
        return list(style_rules) + [("FONTNAME", (0, 0), (-1, -1), self.compliance_font_name)]

    def _build_status_box(self, severity_to_categories: dict, total_element_count: int | None = None):
        
        if not cfg.QA_RESULTS_STATUS_BOX_ENABLED:
            return None

        fail_reasons = self._collect_failed_validation_reasons(
            severity_to_categories,
            (cfg.QA_SEVERITY_LABEL_BLOCKER, cfg.QA_SEVERITY_LABEL_MAJOR),
        )
        warn_reasons = self._collect_failed_validation_reasons(
            severity_to_categories,
            (cfg.QA_SEVERITY_LABEL_MINOR, cfg.QA_SEVERITY_LABEL_WARNING),
        )

        if fail_reasons:
            title = cfg.QA_RESULTS_STATUS_FAILED_TITLE
            label = cfg.QA_RESULTS_STATUS_FAILED_REASON_LABEL
            lines = fail_reasons
            text_color = cfg.QA_RESULTS_STATUS_FAILED_TEXT_COLOR
            inner_border_color = cfg.QA_RESULTS_STATUS_FAILED_INNER_BORDER_COLOR
            outer_bg = cfg.QA_RESULTS_STATUS_FAILED_OUTER_BACKGROUND
        elif warn_reasons:
            title = cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_TITLE
            label = cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_NOTE_LABEL
            lines = [cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_NOTE_TEXT]
            text_color = cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_TEXT_COLOR
            inner_border_color = cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_INNER_BORDER_COLOR
            outer_bg = cfg.QA_RESULTS_STATUS_PASSED_WITH_WARNING_OUTER_BACKGROUND
        else:
            title = cfg.QA_RESULTS_STATUS_PASSED_TITLE
            label = cfg.QA_RESULTS_STATUS_PASSED_NOTE_LABEL
            lines = [cfg.QA_RESULTS_STATUS_PASSED_NOTE_TEXT]
            text_color = cfg.QA_RESULTS_STATUS_PASSED_TEXT_COLOR
            inner_border_color = cfg.QA_RESULTS_STATUS_PASSED_INNER_BORDER_COLOR
            outer_bg = cfg.QA_RESULTS_STATUS_PASSED_OUTER_BACKGROUND

        status_style = self._failed_status_style()
        status_style.textColor = text_color
        content = self._status_content_html(
            title,
            label,
            lines,
            total_element_count=total_element_count,
        )
        total_width = sum(cfg.QA_RESULTS_LIST_TABLE_COL_WIDTHS)
        inner_width = max(1, total_width - (2 * cfg.QA_RESULTS_FAILED_STATUS_OUTER_PADDING))
        inner_table = Table([[Paragraph(content, status_style)]], colWidths=[inner_width])
        inner_table.setStyle(
            TableStyle(
                self._with_compliance_font(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_INNER_BACKGROUND),
                        ("BOX", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_INNER_BORDER_WIDTH, inner_border_color),
                        ("LEFTPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_CELL_PADDING),
                        ("RIGHTPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_CELL_PADDING),
                        ("TOPPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_CELL_PADDING),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_CELL_PADDING),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
        )
        outer_table = Table([[inner_table]], colWidths=[total_width])
        outer_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), outer_bg),
                    ("BOX", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_BORDER_WIDTH, cfg.QA_RESULTS_FAILED_STATUS_BORDER_COLOR),
                    ("LEFTPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
                    ("RIGHTPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
                    ("TOPPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), cfg.QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return outer_table

    def _build_results_list_table(self, severity_to_categories: dict) -> Table:
        
        table_data = [list(cfg.QA_RESULTS_LIST_TABLE_HEADERS)]

        for row in self._collect_results_table_rows(severity_to_categories):
            table_data.append(
                [
                    Paragraph(row[0], self.compliance_text_style),
                    Paragraph(row[1], self.compliance_text_style),
                    Paragraph(row[2], self.compliance_text_style),
                    Paragraph(row[3], self.compliance_text_style),
                    Paragraph(row[4], self.compliance_text_style),
                ]
            )

        table = Table(
            table_data,
            repeatRows=1,
            colWidths=list(cfg.QA_RESULTS_LIST_TABLE_COL_WIDTHS),
        )
        table.setStyle(
            TableStyle(self._with_compliance_font(cfg.QA_RESULTS_LIST_TABLE_STYLE))
        )
        return table
    #Build left-side results content containing the donut chart.
    def _build_results_left_content(self, passed_percent: float, failed_percent: float) -> Table:
        
        left_table = Table(
            [
                
                [Spacer(1, cfg.QA_RESULTS_DONUT_SPACER)],
                [self._build_results_donut_drawing(passed_percent, failed_percent)],
            ],
            colWidths=[cfg.QA_RESULTS_CONTENT_COL_WIDTHS[0]],
        )
        left_table.setStyle(
            TableStyle(cfg.QA_RESULTS_LEFT_CONTENT_TABLE_STYLE)
        )
        return left_table
    #Build right-side results content with severity labels and metric bars.
    def _build_results_right_content(self, severity_counts: dict, total_failed_elements: int) -> Table:
        
        total_failed_elements = total_failed_elements or cfg.QA_RESULTS_SEVERITY_MAX_FALLBACK
        rows = []

        severity_label_style = copy(self.compliance_text_style)
        severity_label_style.fontName = self.compliance_font_name
        severity_label_style.fontSize = cfg.QA_RESULTS_SEVERITY_FONT_SIZE
        severity_label_style.leading = max(
            cfg.QA_RESULTS_SEVERITY_FONT_SIZE + 2,
            severity_label_style.leading,
        )

        for severity_label in cfg.QA_RESULTS_SEVERITY_ORDER:
            count = severity_counts.get(severity_label, 0)
            passed_percent = self._calculate_percent(
                max(total_failed_elements - count, 0),
                total_failed_elements,
            )
            severity_row = Table(
                [[
                    Paragraph(
                        cfg.QA_RESULTS_SEVERITY_DISPLAY[severity_label],
                        severity_label_style,
                    ),
                    self._build_metric_progress_bar_drawing(
                        passed_percent,
                        str(count),
                        fill_color=cfg.QA_COMPLIANCE_GREEN,
                        track_color=cfg.QA_COMPLIANCE_RED,
                        text_color=(
                            cfg.QA_COMPLIANCE_GREEN
                            if passed_percent >= cfg.QA_PROGRESS_COMPLETE_THRESHOLD
                            else cfg.QA_COMPLIANCE_RED
                        ),
                    ),
                ]],
                colWidths=list(cfg.QA_RESULTS_RIGHT_ROW_COL_WIDTHS[:2]),
            )
            severity_row.setStyle(
                TableStyle(cfg.QA_RESULTS_RIGHT_ROW_TABLE_STYLE)
            )
            rows.append([severity_row])

        right_table = Table(rows, colWidths=[cfg.QA_RESULTS_CONTENT_COL_WIDTHS[1]])
        right_table.setStyle(
            TableStyle(cfg.QA_RESULTS_RIGHT_CONTENT_TABLE_STYLE)
        )
        return right_table
    #Build the labels row for the results section.
    def _build_results_labels_table(self) -> Table:
        
        labels_table = Table(
            [[cfg.QA_RESULTS_LEFT_SUBTITLE_1, cfg.QA_EMPTY_STRING, cfg.QA_RESULTS_RIGHT_TITLE]],
            colWidths=list(cfg.QA_RESULTS_TABLE_COL_WIDTHS),
        )
        labels_table.setStyle(
            TableStyle(self._with_compliance_font(cfg.QA_RESULTS_LABELS_TABLE_STYLE))
        )
        return labels_table
    #Build the top-level split table for the results section.
    def _build_results_section_table(self, passed_percent: float, failed_percent: float, severity_counts: dict, total_failed_elements: int) -> Table:
        
        table = Table(
            [[
                self._build_results_left_content(passed_percent, failed_percent),
                cfg.QA_EMPTY_STRING,
                self._build_results_right_content(severity_counts, total_failed_elements),
            ]],
            colWidths=list(cfg.QA_RESULTS_TABLE_COL_WIDTHS),
        )
        table.setStyle(
            TableStyle(cfg.QA_RESULTS_SECTION_TABLE_STYLE)
        )
        return table

    #Build the horizontal divider below the results labels row.
    def _build_results_horizontal_divider(self) -> Drawing:
        
        total_width = sum(cfg.QA_RESULTS_TABLE_COL_WIDTHS)
        inset = cfg.QA_RESULTS_HORIZONTAL_DIVIDER_SIDE_INSET
        drawing = Drawing(total_width, cfg.QA_RESULTS_HORIZONTAL_DIVIDER_HEIGHT)
        y = cfg.QA_RESULTS_HORIZONTAL_DIVIDER_HEIGHT / 2
        drawing.add(
            Line(
                inset,
                y,
                total_width - inset,
                y,
                strokeColor=cfg.QA_RESULTS_HORIZONTAL_DIVIDER_COLOR,
                strokeWidth=cfg.QA_RESULTS_HORIZONTAL_DIVIDER_WIDTH,
            )
        )
        return drawing
    #Append the full results section flowables to the document.
    def _append_results_section(self, elements, severity_to_categories):
        
        if not cfg.QA_RESULTS_SECTION_ENABLED:
            return

        _, failed_total, severity_counts = self._collect_results_distribution_stats(
            severity_to_categories
        )
        total_element_count = self.context.get(cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY)
        if not isinstance(total_element_count, int) or total_element_count < 0:
            total_element_count = self._collect_total_element_count(severity_to_categories)

        failed_percent = self._calculate_percent(failed_total, total_element_count)
        passed_percent = max(0.0, cfg.QA_PERCENT_SCALE - failed_percent)

        elements.append(Spacer(1, cfg.QA_RESULTS_SECTION_SPACER_BEFORE))
        elements.append(
            self._build_results_section_table(
                passed_percent,
                failed_percent,
                severity_counts,
                failed_total,
            )
        )
        elements.append(Spacer(1, cfg.QA_RESULTS_LABELS_TO_DIVIDER_SPACER))
        elements.append(self._build_results_labels_table())
        elements.append(Spacer(1, cfg.QA_RESULTS_LABELS_TO_DIVIDER_SPACER))
        elements.append(self._build_results_horizontal_divider())
        elements.append(Spacer(1, cfg.QA_RESULTS_TABLE_SPACER_AFTER_DIVIDER))
        elements.append(self._build_results_list_table(severity_to_categories))
        total_element_count = self.context.get(cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY)
        if not isinstance(total_element_count, int) or total_element_count < 0:
            total_element_count = self._collect_total_element_count(severity_to_categories)
        status_box = self._build_status_box(
            severity_to_categories,
            total_element_count=total_element_count,
        )
        if status_box is not None:
            elements.append(Spacer(1, cfg.QA_RESULTS_FAILED_STATUS_SPACER_BEFORE))
            elements.append(status_box)
        elements.append(Spacer(1, cfg.QA_RESULTS_SECTION_SPACER_AFTER))

    def _append_failed_elements_page(self, elements, severity_to_categories: dict):
        if not cfg.QA_FAILED_ELEMENTS_PAGE_ENABLED:
            return

        failed_by_severity = self._collect_failed_checks_by_severity(severity_to_categories)

        # Avoid adding a header-only page when there are no failed elements to show.
        if not failed_by_severity:
            return

        elements.append(PageBreak())
        elements.append(self.create_heading(1, cfg.QA_FAILED_ELEMENTS_PAGE_TITLE))
        elements.append(Spacer(1, cfg.QA_FAILED_ELEMENTS_PAGE_TITLE_SPACER))

        for severity_label, failed_categories in failed_by_severity:
            elements.append(self.create_heading(cfg.QA_DEFAULT_SEVERITY_HEADING_LEVEL, severity_label))
            elements.append(Spacer(1, cfg.QA_SEVERITY_SPACER_HEIGHT))
            self._process_categories(elements, failed_categories)

    #Build labels row for the compliance section.
    def _build_compliance_section_table(self, category_stats, total_element_count: int, model_percent_value: float) -> Table:
        rows = []
        ordered_categories = list(cfg.QA_COMPLIANCE_CATEGORY_ORDER)
        for raw_category_name in category_stats.keys():
            if raw_category_name not in ordered_categories:
                ordered_categories.append(raw_category_name)

        for raw_category_name in ordered_categories:
            stats = category_stats.get(raw_category_name, {})
            failed_count = stats.get(cfg.QA_STATS_FAILED_KEY, 0)

            failed_percent = self._calculate_percent(failed_count, total_element_count)
            passed_percent = max(0.0, cfg.QA_PERCENT_SCALE - failed_percent)
            rows.append(
                [
                    Paragraph(
                        self._format_compliance_category_name(raw_category_name),
                        self.compliance_text_style,
                    ),
                    self._build_progress_bar_drawing(
                        passed_percent,
                        fill_color=cfg.QA_COMPLIANCE_GREEN,
                        track_color=cfg.QA_COMPLIANCE_RED,
                        text_color=(
                            cfg.QA_COMPLIANCE_GREEN
                            if passed_percent >= cfg.QA_PROGRESS_COMPLETE_THRESHOLD
                            else cfg.QA_COMPLIANCE_RED
                        ),
                    ),
                    cfg.QA_EMPTY_STRING,
                ]
            )

        rows[0][2] = self._build_model_ring_drawing(model_percent_value)

        table = Table(rows, colWidths=list(cfg.QA_COMPLIANCE_TABLE_COL_WIDTHS))

        table.setStyle(TableStyle(cfg.QA_COMPLIANCE_SECTION_TABLE_STYLE))
        return table

    #Build labels row for the compliance section.
    def _build_compliance_labels_table(self) -> Table:
        
        labels_table = Table(
            [[cfg.QA_COMPLIANCE_CATEGORY_LABEL, cfg.QA_EMPTY_STRING, cfg.QA_COMPLIANCE_MODEL_LABEL]],
            colWidths=list(cfg.QA_COMPLIANCE_TABLE_COL_WIDTHS),
        )
        labels_table.setStyle(
            TableStyle(self._with_compliance_font(cfg.QA_COMPLIANCE_LABELS_TABLE_STYLE))
        )
        return labels_table

    #Build horizontal divider for the compliance section.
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
    #Append the compliance section flowables to the document.
    def _append_compliance_section(self, elements, severity_to_categories):
       
        if not cfg.QA_COMPLIANCE_SECTION_ENABLED:
            return

        category_stats, _ = self._collect_compliance_stats(
            severity_to_categories
        )
        total_element_count = self.context.get(cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY)
        if not isinstance(total_element_count, int) or total_element_count < 0:
            total_element_count = self._collect_total_element_count(severity_to_categories)

        model_percent_value = self._calculate_cumulative_category_compliance(
            category_stats,
            total_element_count,
        )

        elements.append(Spacer(1, cfg.QA_COMPLIANCE_SECTION_SPACER_BEFORE))
        elements.append(
            self._build_compliance_section_table(category_stats, total_element_count, model_percent_value)
        )
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_LABELS_SPACER))
        elements.append(self._build_compliance_labels_table())
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_LABELS_TO_DIVIDER_SPACER))
        elements.append(self._build_compliance_horizontal_divider())
        elements.append(Spacer(1, cfg.QA_COMPLIANCE_SECTION_SPACER_AFTER))

    # Main PDF generation

    def generate_pdf_report(self, data: list, context: dict | None = None) -> bytes:
        logger.info(cfg.QA_LOG_INFO_REPORT_START)

        self._validate_data(data)
        if context is not None:
            self.context = self._normalize_context(context)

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
            self._append_results_section(elements, severity_to_categories)
            self._append_failed_elements_page(elements, severity_to_categories)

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