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
from reportlab.lib import colors

import BIM.config as cfg

from ..utility.logger import get_logger
from .report import Report

logger = get_logger(__name__)

"""
QA report class that generates a PDF report from the given data.
"""
class QAReport(Report):

    def __init__(self):
        self.styles = getSampleStyleSheet()

        self.table_cell_style = copy(self.styles["BodyText"])
        self.table_cell_style.fontName = cfg.QA_TABLE_FONT_NAME
        self.table_cell_style.fontSize = cfg.QA_TABLE_FONT_SIZE
        self.table_cell_style.leading = max(
            cfg.QA_TABLE_FONT_SIZE + 2, self.table_cell_style.leading
        )

    # Formatting helpers

    def create_heading(self, level: int, text: str):
        heading_map = {1: "Heading1", 2: "Heading2", 3: "Heading3"}
        return Paragraph(text, self.styles[heading_map.get(level, "Heading3")])

    def create_normal_text(self, text: str):
        return Paragraph(text, self.styles["BodyText"])

    def create_bullet_list(self, items: list):
        return ListFlowable(
            [Paragraph(item, self.styles["BodyText"]) for item in items],
            bulletType="bullet",
        )

    def create_numbered_list(self, items: list):
        return ListFlowable(
            [Paragraph(item, self.styles["BodyText"]) for item in items],
            bulletType="1",
            bulletFormat="%s.",
        )

    # Data processing helpers

    def _validate_data(self, data):
        if data is None:
            raise ValueError("QA report data is None")

        if not isinstance(data, list):
            raise TypeError(
                f"QA report data must be a list, got {type(data).__name__}"
            )

    def _aggregate_severity_to_categories(self, data: list) -> dict:
        severity_to_categories = {}

        for top_level_check in data:
            if not isinstance(top_level_check, dict):
                continue

            for severity_label, categories in top_level_check.items():
                severity_to_categories[severity_label] = categories

        return severity_to_categories

    def _format_category_name(self, raw_category_name: str) -> str:
        words = str(raw_category_name).replace("_", " ").split()

        return " ".join(
            [w.upper() if w.lower() == "qa" else w.capitalize() for w in words]
        )

    # Table builders
 
    def _build_category_table_data(self, checks: list) -> list:

        table_data = [list(cfg.QA_TABLE_COL_HEADERS)]
        row_index = 1

        for check in checks or []:

            if not isinstance(check, dict):
                continue

            issue_type = str(check.get("issue_type", ""))

            for e in check.get("data", []) or []:

                if not isinstance(e, dict):
                    continue

                table_data.append(
                    [
                        row_index,
                        Paragraph(str(e.get("element_name", "")), self.table_cell_style),
                        Paragraph(str(e.get("element_id", "")), self.table_cell_style),
                        Paragraph(str(e.get("global_id", "")), self.table_cell_style),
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

    def _add_report_title(self, elements):

        elements.append(self.create_heading(1, cfg.REPORT_TITLE))
        elements.append(Spacer(1, cfg.QA_TITLE_SPACER_HEIGHT))

    def _process_categories(self, elements, categories):

        rendered_any_category = False

        for raw_category_name, checks in categories.items():

            if not checks:
                continue

            rendered_any_category = True

            pretty_name = self._format_category_name(raw_category_name)

            elements.append(self.create_normal_text(f"• {pretty_name}"))
            elements.append(Spacer(1, cfg.QA_CATEGORY_SPACER_HEIGHT))

            table_data = self._build_category_table_data(checks)

            if len(table_data) == 1:

                elements.append(self.create_normal_text("No checks found"))
                elements.append(
                    Spacer(1, cfg.QA_AFTER_CATEGORY_TABLE_SPACER_HEIGHT)
                )
                continue

            elements.append(self._build_category_table(table_data))

            elements.append(
                Spacer(1, cfg.QA_AFTER_CATEGORY_TABLE_SPACER_HEIGHT)
            )

        return rendered_any_category

    def _process_severities(self, elements, severity_to_categories):

        for severity_label in cfg.QA_SEVERITY_ORDER:

            categories = severity_to_categories.get(severity_label)

            elements.append(self.create_heading(2, severity_label))
            elements.append(Spacer(1, cfg.QA_SEVERITY_SPACER_HEIGHT))

            if not categories or not isinstance(categories, dict):

                elements.append(self.create_normal_text("No checks found"))

                elements.append(
                    Spacer(1, cfg.QA_AFTER_SEVERITY_EMPTY_SPACER_HEIGHT)
                )

                continue

            rendered = self._process_categories(elements, categories)

            if not rendered:

                elements.append(self.create_normal_text("No checks found"))

                elements.append(
                    Spacer(1, cfg.QA_AFTER_SEVERITY_EMPTY_SPACER_HEIGHT)
                )

    # Main PDF generation

    def generate_pdf_report(self, data: list) -> bytes:

        logger.info("Generating QA PDF report")

        self._validate_data(data)

        buffer = BytesIO()

        try:

            doc = SimpleDocTemplate(buffer, pagesize=A4)

            elements = []

            self._add_report_title(elements)

            severity_to_categories = self._aggregate_severity_to_categories(data)

            self._process_severities(elements, severity_to_categories)

            doc.build(elements)

            pdf_binary = buffer.getvalue()

            logger.info("QA report generation complete")

            return pdf_binary

        except Exception as error:

            logger.error("Error generating QA PDF report: %s", error)

            raise

        finally:

            buffer.close()