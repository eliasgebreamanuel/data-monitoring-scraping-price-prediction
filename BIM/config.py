import os
from reportlab.lib import colors


class Config:
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/test.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261202_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261702_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/Anna_Rossi _AR_CON_20260223_V01.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_CON_AR_20260227_v1.1.ifc"

    # Valid IFC filename model
    # Make sure the file "ANR_CON_AR_20260303.ifc" exists under BIM/models.
    IFC_FILE_PATH = os.getcwd() + "/BIM/models/" + "ANR_CON_AR_20260303_v2.ifc"


    IFC_MODEL2_FILE_PATH = os.getcwd() + "/BIM/models/" + "ANR_CON_AR_20260227_v1.1.ifc"
    
    SUPPORTED_IFC_CLASSES = frozenset({"IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow","IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })
    VALID_IFC_SCHEMA = "IFC2X3"

    EXCLUDE_BOQ_IFC_CLASSES = frozenset({
    "IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })
    IFC_PHASES = ["CD","SD","DD","TD","IFC","CON","AB","RM"]
    
    IFC_DISCIPLINES = ["AR","ST","ME","EL","PL","ID"]

    IFC_ELEMENTS_DIMENSION_MAPPING = {
        "IfcWall": ["Length", "Width", "Height"],
        "IfcWallStandardCase": ["Length", "Width", "Height"],
        "IfcSlab": ["Perimeter"],
        "IfcColumn": ["Length"],
        "IfcRailing": ["Length"],
        "IfcDoor": ["Height", "Width"],
        "IfcWindow": ["Height", "Width"],
        "IfcCurtainWall": ["Height", "Width"],
    }

    VERSION_REGEX = r"v\d+"
    IFC_LOCATION = ["Int","Ext"]

    BLOCKER = 'BLOCKER'
    MAJOR = 'MAJOR'
    MINOR = 'MINOR'
    WARNING = 'WARNING'
    

    # QA report configuration
    REPORT_FILE_PATH = "report.pdf"
    REPORT_TITLE = "Quality Assurance Report"

    # QA report formatting 
    QA_SEVERITY_ORDER = (
        "Blocker Checks",
        "Major Checks",
        "Minor Checks",
        "Warning Checks",
    )

    QA_FONT_PRIMARY_NAME = "Arial-Black"
    QA_FONT_PRIMARY_TTF = "ARIALBD.TTF"
    QA_FONT_FALLBACK_NAME = "Helvetica-Bold"

    QA_STYLE_BODY_TEXT = "BodyText"
    QA_STYLE_HEADING_1 = "Heading1"
    QA_STYLE_HEADING_2 = "Heading2"
    QA_STYLE_HEADING_3 = "Heading3"
    QA_HEADING_STYLE_BY_LEVEL = {
        1: QA_STYLE_HEADING_1,
        2: QA_STYLE_HEADING_2,
        3: QA_STYLE_HEADING_3,
    }

    QA_BULLET_TYPE = "bullet"
    QA_NUMBERED_BULLET_TYPE = "1"
    QA_NUMBERED_BULLET_FORMAT = "%s."
    QA_CATEGORY_BULLET_PREFIX = "• "
    QA_CATEGORY_NAME_SEPARATOR_OLD = "_"
    QA_CATEGORY_NAME_SEPARATOR_NEW = " "
    QA_CATEGORY_NAME_ACRONYM = "qa"

    QA_REPORT_NONE_ERROR = "QA report data is None"
    QA_REPORT_LIST_TYPE_ERROR = "QA report data must be a list, got {type_name}"
    QA_LOG_WARNING_FONT_REGISTRATION = "Arial Black font could not be registered: %s"
    QA_LOG_WARNING_LOGO_DRAW = "Failed to draw logo on QA report: %s"
    QA_LOG_INFO_REPORT_START = "Generating QA PDF report"
    QA_LOG_INFO_REPORT_COMPLETE = "QA report generation complete"
    QA_LOG_ERROR_REPORT = "Error generating QA PDF report: %s"
    QA_LOGO_PATH_ATTR = "QA_LOGO_PATH"
    QA_DEFAULT_SEVERITY_HEADING_LEVEL = 2

    QA_CHECK_ISSUE_TYPE_KEY = "issue_type"
    QA_CHECK_DATA_KEY = "data"
    QA_CHECK_IS_SUCCESSFUL_KEY = "is_successful"
    QA_ELEMENT_NAME_KEY = "element_name"
    QA_ELEMENT_ID_KEY = "element_id"
    QA_GLOBAL_ID_KEY = "global_id"

    QA_HEADER_TOP_MARGIN = 40
    QA_HEADER_BANNER_HEIGHT = 60
    QA_HEADER_TITLE_Y_OFFSET = 20
    QA_HEADER_LABELS_Y_OFFSET = 18
    QA_HEADER_TITLE_FONT_SIZE = 15
    QA_HEADER_LABEL_FONT_SIZE = 11

    QA_HEADER_LOGO_X = 2
    QA_HEADER_LOGO_Y_OFFSET = 40
    QA_HEADER_LOGO_WIDTH = 152
    QA_HEADER_LOGO_HEIGHT = 52

    QA_HEADER_TITLE_X = 30
    QA_HEADER_LABEL_PROJECT_X = 30
    QA_HEADER_LABEL_VERSION_X = 220
    QA_HEADER_LABEL_PHASE_X = 380

    QA_HEADER_TITLE_TEXT = "ILS BIM MODEL QUALITY & VALIDATION REPORT"
    QA_HEADER_LABEL_PROJECT = "Project:"
    QA_HEADER_LABEL_VERSION = "Version:"
    QA_HEADER_LABEL_PHASE = "Phase:"
    QA_HEADER_LABEL_DATE = "Date:"
    QA_HEADER_DATE_FORMAT = "%Y-%m-%d"
    QA_HEADER_DATE_RIGHT_PADDING = 30

    QA_PAGE_BACKGROUND_COLOR = colors.white
    QA_HEADER_TEXT_COLOR = colors.white
    QA_HEADER_BANNER_COLOR = colors.HexColor("#08954c")

    QA_REPORT_LEFT_MARGIN = 40
    QA_REPORT_RIGHT_MARGIN = 40
    QA_REPORT_TOP_MARGIN = 140
    QA_REPORT_BOTTOM_MARGIN = 40

    # QA compliance section 
    QA_COMPLIANCE_SECTION_ENABLED = True
    QA_COMPLIANCE_CATEGORY_LABEL = "QA pass compliance by category"
    QA_COMPLIANCE_MODEL_LABEL = "Model QA compliance"
    QA_COMPLIANCE_FONT_NAME = "Lucida-Sans-Unicode"
    QA_COMPLIANCE_FONT_TTF = "l_10646.ttf"
    QA_COMPLIANCE_FONT_FALLBACK = "Helvetica"
    QA_COMPLIANCE_FONT_SIZE = 9.5
    QA_COMPLIANCE_LABEL_FONT_SIZE = 8
    QA_LOG_WARNING_COMPLIANCE_FONT_REGISTRATION = "Compliance font could not be registered: %s"

    QA_COMPLIANCE_CATEGORY_SEPARATOR_OLD = "_"
    QA_COMPLIANCE_CATEGORY_SEPARATOR_NEW = " "

    QA_COMPLIANCE_TABLE_COL_WIDTHS = (150, 200, 125)
    QA_COMPLIANCE_SECTION_SPACER_BEFORE = 1
    QA_COMPLIANCE_SECTION_SPACER_AFTER = 1
    QA_COMPLIANCE_ROW_SPACER = 2
    QA_COMPLIANCE_LABELS_SPACER = 1

    QA_COMPLIANCE_TABLE_CELL_LEFT_PADDING = 0
    QA_COMPLIANCE_TABLE_CELL_RIGHT_PADDING = 0
    QA_COMPLIANCE_TABLE_CELL_TOP_PADDING = 4
    QA_COMPLIANCE_TABLE_CELL_BOTTOM_PADDING = 4
    QA_COMPLIANCE_VERTICAL_DIVIDER_WIDTH = 1
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_WIDTH = 1
    QA_COMPLIANCE_DIVIDER_COLOR = colors.HexColor("#B3AFAF")
    QA_COMPLIANCE_VERTICAL_DIVIDER_COLOR = colors.HexColor("#A61515")
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_COLOR = colors.HexColor("#08954c")
    QA_COMPLIANCE_LABELS_TO_DIVIDER_SPACER = 2
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_HEIGHT = 3
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_SIDE_INSET = 0

    QA_COMPLIANCE_PROGRESS_WIDTH = 70
    QA_COMPLIANCE_PROGRESS_HEIGHT = 12
    QA_COMPLIANCE_PROGRESS_X_OFFSET = 24
    QA_COMPLIANCE_PROGRESS_TEXT_GAP = 8
    QA_COMPLIANCE_PROGRESS_TEXT_WIDTH = 20
    QA_COMPLIANCE_PROGRESS_TEXT_SIZE = 9
    QA_COMPLIANCE_PROGRESS_BORDER_WIDTH = 0.5

    QA_COMPLIANCE_RING_SIZE = 100
    QA_COMPLIANCE_RING_THICKNESS = 10
    QA_COMPLIANCE_RING_TEXT_SIZE = 15
    QA_COMPLIANCE_RING_TEXT_Y_OFFSET = 3

    QA_COMPLIANCE_GREEN = colors.HexColor("#08954c")
    QA_COMPLIANCE_RED = colors.HexColor("#D32F2F")
    QA_COMPLIANCE_WHITE = colors.white

    QA_PERCENT_SCALE = 100
    QA_PERCENT_DECIMALS = 0
    QA_PERCENT_SUFFIX = "%"
    QA_PROGRESS_COMPLETE_THRESHOLD = 100
    QA_EMPTY_STRING = ""

    # QA results distribution section
    QA_RESULTS_SECTION_ENABLED = True
    QA_RESULTS_RIGHT_TITLE = "Issues by Severity Level"
    QA_RESULTS_LEFT_SUBTITLE_1 = "QA Check Results Distribution"
    QA_RESULTS_PASSED_LABEL = "Passed"
    QA_RESULTS_FAILED_LABEL = "Failed"
    QA_RESULTS_SEVERITY_ORDER = ("Blocker Checks", "Major Checks", "Minor Checks", "Warning Checks")
    QA_RESULTS_SEVERITY_DISPLAY = {
        "Blocker Checks": "Blocker",
        "Major Checks": "Major",
        "Minor Checks": "Minor",
        "Warning Checks": "Warning",
    }

    QA_RESULTS_SECTION_SPACER_BEFORE = 8
    QA_RESULTS_SECTION_SPACER_AFTER = 8
    QA_RESULTS_LABELS_TO_DIVIDER_SPACER = 2
    QA_RESULTS_TABLE_COL_WIDTHS = (235, 6, 234)
    QA_RESULTS_CONTENT_COL_WIDTHS = (235, 234)
    QA_RESULTS_RIGHT_ROW_COL_WIDTHS = (70, 155, 24)
    QA_RESULTS_TABLE_CELL_TOP_PADDING = 2
    QA_RESULTS_TABLE_CELL_BOTTOM_PADDING = 2
    QA_RESULTS_VERTICAL_DIVIDER_WIDTH = 1
    QA_RESULTS_VERTICAL_DIVIDER_COLOR = colors.HexColor("#A61515")
    QA_RESULTS_HORIZONTAL_DIVIDER_WIDTH = 1
    QA_RESULTS_HORIZONTAL_DIVIDER_COLOR = colors.HexColor("#08954c")
    QA_RESULTS_HORIZONTAL_DIVIDER_HEIGHT = 3
    QA_RESULTS_HORIZONTAL_DIVIDER_SIDE_INSET = 0
    QA_RESULTS_TABLE_SPACER_AFTER_DIVIDER = 4
    QA_RESULTS_LIST_TABLE_HEADERS = (
        "Check ID",
        "Name",
        "Severity",
        "Result",
        "Element Count",
    )
    QA_RESULTS_LIST_TABLE_COL_WIDTHS = (48, 228, 70, 55, 74)
    QA_RESULTS_LIST_HEADER_BACKGROUND = colors.HexColor("#08954c")
    QA_RESULTS_LIST_ROW_BACKGROUND = colors.white
    QA_RESULTS_LIST_ALT_ROW_BACKGROUND = colors.HexColor("#F5F5F5")
    QA_RESULTS_LIST_HEADER_TEXT_COLOR = colors.black
    QA_RESULTS_LIST_GRID_COLOR = colors.HexColor("#D9D9D9")
    QA_RESULTS_LIST_BODY_TEXT_COLOR = colors.black
    QA_RESULTS_LIST_FONT_SIZE = 10
    QA_RESULTS_LIST_HEADER_BOTTOM_PADDING = 6
    QA_RESULTS_LIST_BODY_BOTTOM_PADDING = 5
    QA_RESULTS_RESULT_PASS = "Pass"
    QA_RESULTS_RESULT_FAIL = "Fail"

    QA_RESULTS_TITLE_FONT_SIZE = 8
    QA_RESULTS_SUBTITLE_FONT_SIZE = 8
    QA_RESULTS_SEVERITY_FONT_SIZE = 10.5
    QA_RESULTS_VALUE_FONT_SIZE = 9.5
    QA_RESULTS_LABEL_SPACER = 2
    QA_RESULTS_DONUT_SPACER = 2

    QA_RESULTS_DONUT_SIZE = 140
    QA_RESULTS_DONUT_THICKNESS = 30
    QA_RESULTS_DONUT_CENTER_TEXT_SIZE = 11
    QA_RESULTS_DONUT_CENTER_TEXT_Y_OFFSET = 4
    QA_RESULTS_ARROW_LINE_WIDTH = 1
    QA_RESULTS_ARROW_HEAD_SIZE = 4
    QA_RESULTS_PASSED_ARROW_Y = 92
    QA_RESULTS_FAILED_ARROW_Y = 28
    QA_RESULTS_ARROW_TEXT_SIZE = 8

    QA_RESULTS_SEVERITY_MAX_FALLBACK = 1

    # Table layout
    QA_TABLE_COL_HEADERS = ("No.", "Element Name", "Element ID", "Global ID", "Issue Detected")
    QA_TABLE_COL_WIDTHS = (25, 195, 80, 130, 140)
    QA_TABLE_FONT_NAME = "Times-Roman"  
    QA_TABLE_FONT_SIZE = 11
    QA_TABLE_LEFT_PADDING = 18
    QA_TABLE_HEADER_BACKGROUND = colors.HexColor("#08954c")
    QA_TABLE_GRID_COLOR = "light grey"

    # Spacing
    QA_TITLE_SPACER_HEIGHT = 20
    QA_SEVERITY_SPACER_HEIGHT = 10
    QA_CATEGORY_SPACER_HEIGHT = 5
    QA_AFTER_SEVERITY_EMPTY_SPACER_HEIGHT = 5
    QA_AFTER_CATEGORY_TABLE_SPACER_HEIGHT = 5

    # Table style
    QA_TableStyle = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), QA_TABLE_FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), QA_TABLE_FONT_SIZE),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("WORDWRAP", (0, 0), (-1, -1), "CJK"),
            ("LEFTPADDING", (0, 0), (-1, -1), QA_TABLE_LEFT_PADDING),
    ]

    # QA report assets
    QA_LOGO_PATH = os.path.join(os.getcwd(), "BIM", "logo.png")

REPORT_FILE_PATH = Config.REPORT_FILE_PATH
