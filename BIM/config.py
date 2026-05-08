import os
from reportlab.lib import colors


class Config:
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/test.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261202_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261702_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/Anna_Rossi _AR_CON_20260223_V01.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_CON_AR_20260227_v1.1.ifc"

    # NOTE: API workflow does NOT use this. The IFC comes from the upload.
    # Keep empty by default to avoid accidentally validating a hardcoded model.
    # Set this only for local/offline testing when not using the API.
    IFC_FILE_PATH = ""


    IFC_MODEL2_FILE_PATH = os.getcwd() + "/BIM/models/" + "ANR_CON_AR_20260227_v1.1.ifc"
    
    SUPPORTED_IFC_CLASSES = frozenset({"IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow","IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })
    VALID_IFC_SCHEMA = "IFC2X3"

    EXCLUDE_BOQ_IFC_CLASSES = frozenset({
    "IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })
    IFC_PHASES = ["CD","SD","DD","TD","IFC","CON","AB","RM"]
    
    # Phase code to full meaning mapping
    PHASE_MEANING_MAPPING = {
        "CD": "Conceptual Design",
        "SD": "Schematic Design",
        "DD": "Design Development",
        "TD": "Technical Design",
        "IFC": "IFC Phase",
        "CON": "Construction",
        "AB": "As Built",
        "RM": "Renovation/Maintenance",
    }
    
    IFC_DISCIPLINES = ["AR","ST","ME","EL","PL","ID"]
    IFC_CLASS_GRID = "IfcGrid"
    IFC_CLASS_ELEMENT = "IfcElement"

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

    QA_MODEL_MAX_SIZE_MB = 100

    QA_LENGTH_UNIT_DIMENSIONS = (
        "Length",
        "Width",
        "Height",
        "Perimeter",
        "Depth",
        "Thickness",
    )
    QA_AREA_UNIT_DIMENSIONS = (
        "Area",
        "NetArea",
        "GrossArea",
        "CrossSectionArea",
        "OuterSurfaceArea",
        "GrossFootprintArea",
        "NetSideArea",
        "GrossSideArea",
    )
    QA_VOLUME_UNIT_DIMENSIONS = (
        "Volume",
        "NetVolume",
        "GrossVolume",
    )
    QA_ERROR_NON_COMPUTABLE_QUANTITY = "Base quantities missing or non-computable"

    BLOCKER = 'BLOCKER'
    MAJOR = 'MAJOR'
    MINOR = 'MINOR'
    WARNING = 'WARNING'

    # QTO report configuration
    QTO_REPORT_TITLE = "Quantity Takeoff Report"
    QTO_HEADER_TITLE_X = 30
    QTO_HEADER_TITLE_Y_OFFSET = 20
    QTO_HEADER_TITLE_FONT_SIZE = 14
    QTO_HEADER_LABELS_Y_OFFSET = 16
    QTO_HEADER_LABEL_FONT_SIZE = 10
    QTO_HEADER_LABEL_PROJECT_X = 30
    QTO_HEADER_LABEL_VERSION_X = 300
    QTO_HEADER_LABEL_PHASE_X = 400
    QTO_HEADER_LABEL_DATE_RIGHT_PADDING = 30
    QTO_DATE_FORMAT = "%Y-%m-%d"
    QTO_HEADER_LABEL_PROJECT_TEXT = "Project"
    QTO_HEADER_LABEL_VERSION_TEXT = "Version"
    QTO_HEADER_LABEL_PHASE_TEXT = "Phase"

    QTO_TABLE_GRID_WIDTH = 0.5
    QTO_TABLE_FONT_SIZE = 9
    QTO_TABLE_VALIGN = "MIDDLE"
    QTO_TABLE_REPEAT_ROWS = 1

    QTO_EMPTY_CELL_VALUE = "-"
    QTO_TYPE_UNKNOWN = "Unknown"
    QTO_NAME_DIMENSIONS_REGEX = r"(\d+)\s*[xX]\s*(\d+)"
    QTO_IS_EXTERNAL_TRUE_VALUES = frozenset({"true", "1", "yes"})

    QTO_CLASS_WALL_STANDARD = "IfcWallStandardCase"
    QTO_CLASS_SLAB = "IfcSlab"
    QTO_CLASS_COLUMN = "IfcColumn"
    QTO_CLASS_RAILING = "IfcRailing"
    QTO_CLASS_BEAM = "IfcBeam"

    QTO_SECTION_CONCRETE_TITLE = "1. Concrete works"
    QTO_SECTION_CONCRETE_COLUMN_TITLE = "1.1 Column"
    QTO_SECTION_CONCRETE_SLAB_TITLE = "1.2 Slab"
    QTO_SECTION_MASONRY_TITLE = "2. Masonry works"
    QTO_SECTION_MASONRY_EXTERNAL_TITLE = "2.1 External"
    QTO_SECTION_MASONRY_INTERNAL_TITLE = "2.2 Internal"
    QTO_SECTION_RAILING_TITLE = "3. Railing works"
    QTO_SECTION_RAILING_GLASS_TITLE = "3.1 Glass railing"

    QTO_ITEM_PREFIX_COLUMN = "1.1"
    QTO_ITEM_PREFIX_SLAB = "1.2"
    QTO_ITEM_PREFIX_MASONRY = "2.1"
    QTO_ITEM_PREFIX_RAILING = "3.1"

    QTO_SPACER_4 = 4
    QTO_SPACER_6 = 2
    QTO_SPACER_8 = 8
    QTO_SPACER_10 = 10
    QTO_SPACER_12 = 12

    QTO_COLUMN_TABLE_HEADERS = (
        "Item No",
        "Type",
        "Count",
        "Width (m)",
        "Depth (m)",
        "Height (m)",
        "Net volume (m3)",
        "Total Net Volume (m3)",
    )
    QTO_COLUMN_TABLE_WIDTHS = (45, 150, 40, 55, 55, 55, 85, 110)

    QTO_SLAB_TABLE_HEADERS = (
        "Item No",
        "Type",
        "Count",
        "Thickness(m)",
        "Net Area(m2)",
        "Net Volume(m3)",
        "Total Net Volume(m3)",
    )
    QTO_SLAB_TABLE_WIDTHS = (50, 100, 45, 80, 60, 90, 110)

    QTO_MASONRY_TABLE_HEADERS = (
        "Item No",
        "Type",
        "Thickness(cm)",
        "Net Area(m2)",
    )
    QTO_MASONRY_TABLE_WIDTHS = (55, 190, 80, 120)

    QTO_RAILING_TABLE_HEADERS = (
        "Item No",
        "Type",
        "Count",
        "Height (cm)",
        "Length (m)",
    )
    QTO_RAILING_TABLE_WIDTHS = (55, 185, 45, 85, 90)

    QTO_MASONRY_INTERNAL_TOKENS = ("ar_int", "_int_", "interior")
    QTO_MASONRY_EXTERNAL_TOKENS = ("ar_ext", "_ext_", "exterior")
    QTO_LOG_WARNING_FONT_REGISTRATION = "QTO font registration failed, using fallback: %s"
    QTO_LOG_WARNING_LOGO_DRAW = "Failed to draw QTO logo: %s"

    QTO_KEY_PROPERTIES = "Properties"
    QTO_KEY_BASE_QUANTITIES = "BaseQuantities"
    QTO_KEY_IFC_TYPE = "IFC Type"
    QTO_KEY_NAME = "Name"
    QTO_KEY_IS_EXTERNAL = "IsExternal"
    QTO_KEY_REFERENCE = "Reference"

    QTO_PSET_WALL_COMMON = "Pset_WallCommon"
    QTO_PSET_RAILING_COMMON = "Pset_RailingCommon"
    QTO_PSET_QTO = "Pset_QuantityTakeOff"

    QTO_BUCKET_EXTERNAL = "external"
    QTO_BUCKET_INTERNAL = "internal"

    QTO_QUANTITY_WIDTH = "Width"
    QTO_QUANTITY_NET_VOLUME = "NetVolume"
    QTO_QUANTITY_NET_AREA = "NetArea"
    QTO_QUANTITY_NET_SIDE_AREA = "NetSideArea"
    QTO_QUANTITY_LENGTH = "Length"
    QTO_PROPERTY_HEIGHT = "Height"

    QTO_BASE_QUANTITY_KEYS = (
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

    # Source model length values are converted to meters for report display/quantities.
    # Use 0.01 when source length is centimeters, 0.001 for millimeters, 1.0 for meters.
    QTO_LENGTH_TO_METER_FACTOR = 0.01

    QTO_NUMBER_DECIMALS = 2

    # BOQ report configuration
    BOQ_ROUTE_PREFIX = "/bim/boq"
    BOQ_ROUTE_TAG = "BOQ"
    BOQ_REPORT_ENDPOINT = "/report"
    BOQ_REPORT_ROUTE_PATH = "/bim/boq/report"

    BOQ_EMPTY_TEMP_PATH = ""
    BOQ_MISSING_FILENAME_LABEL = "<missing>"
    BOQ_UPLOAD_FILE_EXTENSION = ".ifc"
    BOQ_PDF_MEDIA_TYPE = "application/pdf"
    BOQ_PDF_CONTENT_DISPOSITION = 'attachment; filename="boq_report.pdf"'
    BOQ_REPORT_FILENAME = "boq_report.pdf"
    BOQ_STATUS_BAD_REQUEST = 400
    BOQ_STATUS_INTERNAL_ERROR = 500

    BOQ_REQUEST_HEADER_PROJECT_KEYS = ("x-project-name", "project-name", "x-project", "project")
    BOQ_REQUEST_HEADER_VERSION_KEYS = ("x-version", "version")
    BOQ_REQUEST_HEADER_PHASE_KEYS = ("x-phase", "phase")

    BOQ_FILENAME_SEPARATOR = "_"
    BOQ_VERSION_PREFIX = "v"
    BOQ_VERSION_DECIMAL_SEPARATOR = "."
    BOQ_CONTEXT_PROJECT_KEY = "project"
    BOQ_CONTEXT_VERSION_KEY = "version"
    BOQ_CONTEXT_PHASE_KEY = "phase"
    BOQ_CONTEXT_COUNTRY_KEY = "country"

    QTO_CONTEXT_PROJECT_KEY = BOQ_CONTEXT_PROJECT_KEY
    QTO_CONTEXT_VERSION_KEY = BOQ_CONTEXT_VERSION_KEY
    QTO_CONTEXT_PHASE_KEY = BOQ_CONTEXT_PHASE_KEY

    BOQ_LOG_INFO_REQUEST_RECEIVED = "Received BOQ report request at route=%s filename=%s"
    BOQ_LOG_ERROR_EMPTY_UPLOAD = "Empty upload received at route=%s"
    BOQ_LOG_ERROR_UNSUPPORTED_EXTENSION = "Unsupported file extension '%s' at route=%s"
    BOQ_LOG_ERROR_PARSE_IFC = "Failed to parse IFC at route=%s: %s"
    BOQ_LOG_ERROR_NO_ELEMENTS = "No elements returned for IFC upload at route=%s"
    BOQ_LOG_ERROR_GENERATE_REPORT = "BOQ report generation error at route=%s: %s"
    BOQ_LOG_ERROR_EMPTY_REPORT = "Generated empty BOQ report at route=%s"
    BOQ_LOG_ERROR_UNEXPECTED = "Unexpected BOQ error at route=%s: %s"
    BOQ_LOG_WARNING_CLEANUP = "Failed to remove temporary IFC file '%s': %s"
    BOQ_INVALID_UPLOAD_DETAIL = "File must not be empty."
    BOQ_UNSUPPORTED_EXTENSION_DETAIL = "Only .ifc files are supported."
    BOQ_INVALID_IFC_DETAIL_TEMPLATE = "Invalid IFC file: {error}"
    BOQ_NO_ELEMENTS_DETAIL = "Failed to extract elements from IFC model."
    BOQ_GENERATE_REPORT_DETAIL_TEMPLATE = "Failed to generate BOQ report: {error}"
    BOQ_EMPTY_REPORT_DETAIL = "Generated BOQ report is empty."
    BOQ_UNEXPECTED_ERROR_DETAIL_TEMPLATE = "Unexpected error while generating BOQ report: {error}"

    BOQ_LOG_WARNING_FONT_REGISTRATION = "BOQ font registration failed, using fallback: %s"
    BOQ_LOG_WARNING_LOGO_DRAW = "Failed to draw BOQ logo: %s"
    BOQ_LOG_WARNING_INVALID_DATA = "BOQ report received invalid data type '%s'; falling back to an empty list."
    BOQ_LOG_INFO_BUILD_START = "Building BOQ PDF report for %s elements."
    BOQ_LOG_INFO_BUILD_COMPLETE = "BOQ PDF report generation completed successfully."
    BOQ_LOG_ERROR_GENERATION = "Error generating BOQ PDF report: %s"
    BOQ_LOG_WARNING_BUFFER_CLOSE = "Failed to close BOQ PDF buffer: %s"
    BOQ_FOOTNOTE_TEXT_ITALY = "Rates are derived from Regione Lombardia 2025 Prezzario"
    BOQ_FOOTNOTE_TEXT_ETHIOPIA = "Rates are derived from 2018 2nd Quarter Construction Works direct cost"
    BOQ_FOOTNOTE_BOX_HEIGHT = 18
    BOQ_FOOTNOTE_BOX_SIDE_MARGIN = 36
    BOQ_FOOTNOTE_BOX_BOTTOM_MARGIN = 12
    BOQ_FOOTNOTE_FONT_SIZE = 8

    BOQ_HEADER_TITLE_TEXT = "Bill of Quantities Report"
    BOQ_HEADER_STROKE_WIDTH = 0
    BOQ_HEADER_FILL = 1
    BOQ_LOGO_PRESERVE_ASPECT_RATIO = True
    BOQ_LOGO_MASK = "auto"

    BOQ_REPORT_BODY_FONT_NAME = "Helvetica"
    BOQ_DESCRIPTION_KEY = "Description"
    BOQ_DESCRIPTION_OLD_SEPARATOR = "_"
    BOQ_DESCRIPTION_NEW_SEPARATOR = " "

    BOQ_SECTION_CONCRETE_TITLE = "1. Concrete Work"
    BOQ_SECTION_COLUMN_TITLE = "1.1 Column"
    BOQ_SECTION_COLUMN_CODE = "1.11"
    BOQ_SECTION_COLUMN_UNIT = "m³"
    BOQ_SECTION_COLUMN_DESC_DEFAULT = "Column concrete work"

    BOQ_SECTION_SLAB_TITLE = "1.2 Slab"
    BOQ_SECTION_SLAB_CODE = "1.21"
    BOQ_SECTION_SLAB_UNIT = "m³"
    BOQ_SECTION_SLAB_DESC_DEFAULT = "Slab concrete work"

    BOQ_SECTION_MASONRY_TITLE = "2. Masonry works"
    BOQ_SECTION_MASONRY_EXTERNAL_CODE = "2.10"
    BOQ_SECTION_MASONRY_INTERNAL_CODE = "2.20"
    BOQ_SECTION_MASONRY_UNIT = "m²"
    BOQ_SECTION_MASONRY_EXTERNAL_DESC_DEFAULT = "External masonry work"
    BOQ_SECTION_MASONRY_INTERNAL_DESC_DEFAULT = "Internal masonry work"

    BOQ_SECTION_RAILING_TITLE = "3. Railing works"
    BOQ_SECTION_RAILING_CODE = "3.11"
    BOQ_SECTION_RAILING_UNIT = "m"
    BOQ_SECTION_RAILING_DESC_DEFAULT = "Railing work"

    
    BOQ_TABLE_HEADERS = ("Item No", "Description", "Unit", "QTY", "Rate", "Amount")
    BOQ_TABLE_COL_WIDTHS = (50, 300, 55, 50, 50, 50)
    BOQ_TABLE_REPEAT_ROWS = 1

    # BOQ Summary Page Configuration
    BOQ_SUMMARY_TITLE = "Summary"
    BOQ_SUMMARY_TABLE_HEADERS = ("Item No", "Description", "Total Value")
    BOQ_SUMMARY_TABLE_COL_WIDTHS = (80, 280, 160)
    BOQ_SUMMARY_GROUPS = [
        ("1", "Concrete works"),
        ("2", "Masonry works"),
        ("3", "Railing works"),
    ]
    BOQ_SUMMARY_TOTAL_LABEL = ""
    BOQ_SUMMARY_TOTAL_DESCRIPTION = "TOTAL Carried To Summary"
    BOQ_SUMMARY_SPACER_HEIGHT = 12
    BOQ_SUMMARY_TITLE_FONT_SIZE = 14
    BOQ_SUMMARY_TITLE_BOLD = True
    BOQ_TABLE_BODY_FONT_NAME = "Helvetica"
    BOQ_TABLE_BODY_ALIGN = "CENTER"
    BOQ_TABLE_HEADER_ALIGN = "CENTER"
    BOQ_SECTION_TITLE_MAJOR_REGEX = r"^\d+\.\s"
    BOQ_SECTION_TITLE_MINOR_REGEX = r"^\d+\.\d+\s"

    BOQ_PRICING_LOG_LEVEL = "WARNING"
    BOQ_PRICING_UNMATCHED_SOURCE = "unmatched"
    BOQ_PRICING_MATCHED_SOURCE = "materials.unit_price"
    BOQ_PRICING_MONEY_QUANTIZE = "0.01"
    BOQ_PRICING_TEXT_NORMALIZE_REGEX = r"\s+"
    BOQ_PRICING_TOKEN_SPLIT_REGEX = r"[^a-z0-9]+"
    BOQ_PRICING_DIMENSION_REGEX = r"(\d+(?:\.\d+)?)\s*(mm|cm|m)\b"
    BOQ_PRICING_UNIT_ALIASES = {
        "sqm": "m2",
        "sqmeter": "m2",
        "squaremeter": "m2",
        "sqmetre": "m2",
        "squaremetre": "m2",
        "m2": "m2",
        "m3": "m3",
        "cubicmeter": "m3",
        "cubicmetre": "m3",
        "cbm": "m3",
        "meter": "m",
        "metre": "m",
        "meters": "m",
        "metres": "m",
        "inch": "in",
        "inches": "in",
        "feet": "ft",
        "foot": "ft",
    }
    BOQ_PRICING_SCORE_UNIT_MATCH = 50
    BOQ_PRICING_SCORE_UNIT_MISMATCH = -20
    BOQ_PRICING_SCORE_CATEGORY_MATCH = 60
    BOQ_PRICING_SCORE_SUBCATEGORY_MATCH = 45
    BOQ_PRICING_SCORE_CATEGORY_MISMATCH = -60
    BOQ_PRICING_SCORE_CODE_EXACT = 25
    BOQ_PRICING_SCORE_CODE_CONTAINS = 10
    BOQ_PRICING_SCORE_CODE_TEXT_CONTAINS = 5
    BOQ_PRICING_SCORE_TOKEN_OVERLAP_FACTOR = 12
    BOQ_PRICING_SCORE_TOKEN_SUBSET = 8
    BOQ_PRICING_SCORE_DIMENSION_MATCH = 40
    BOQ_PRICING_SCORE_DIMENSION_MISMATCH = -20
    BOQ_PRICING_SCORE_UNIT_EXACT_BONUS = 10
    BOQ_PRICING_CANDIDATE_QUERY = """
        SELECT
            material_uuid,
            sku,
            name,
            dimension,
            description,
            category,
            sub_category,
            location,
            unit_of_measurement,
            unit_price,
            updated_at
        FROM materials
    """
    

    # QA report configuration
    REPORT_FILE_PATH = "report.pdf"
    REPORT_TITLE = "Quality Assurance Report"

    # QA report formatting 
    QA_SEVERITY_LABEL_BLOCKER = "Blocker Checks"
    QA_SEVERITY_LABEL_MAJOR = "Major Checks"
    QA_SEVERITY_LABEL_MINOR = "Minor Checks"
    QA_SEVERITY_LABEL_WARNING = "Warning Checks"
    QA_SEVERITY_ORDER = (
        QA_SEVERITY_LABEL_BLOCKER,
        QA_SEVERITY_LABEL_MAJOR,
        QA_SEVERITY_LABEL_MINOR,
        QA_SEVERITY_LABEL_WARNING,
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
    QA_CHECK_SEVERITY_KEY = "severity"
    QA_CHECK_CATEGORY_KEY = "category"
    QA_ELEMENT_NAME_KEY = "element_name"
    QA_ELEMENT_ID_KEY = "element_id"
    QA_GLOBAL_ID_KEY = "global_id"

    # QA category keys (report data structure)
    QA_CATEGORY_MODEL_IDENTITY = "model_identity_qa_checks"
    QA_CATEGORY_QUANTITY_COMPUTABILITY = "quantity_computability_qa_checks"
    QA_CATEGORY_CATEGORIZATION = "categorization_qa_checks"
    QA_CATEGORY_GEOMETRY_DIMENSIONALITY = "geometry_dimensionality_qa_checks"
    QA_COMPLIANCE_CATEGORY_ORDER = (
        QA_CATEGORY_MODEL_IDENTITY,
        QA_CATEGORY_QUANTITY_COMPUTABILITY,
        QA_CATEGORY_CATEGORIZATION,
        QA_CATEGORY_GEOMETRY_DIMENSIONALITY,
    )

    QA_TASK_RESPONSE_TASK_ID_KEY = "task_id"
    QA_TASK_RESPONSE_NAME_KEY = "name"
    QA_TASK_RESPONSE_STATUS_KEY = "status"
    QA_TASK_RESPONSE_MESSAGE_KEY = "message"
    QA_TASK_STATUS_ERROR = "error"
    QA_TASK_INVALID_RESPONSE_MESSAGE = "Invalid response type"

    # QA colors (set once, use throughout)
    QA_COLOR_WHITE = colors.white
    QA_COLOR_BLACK = colors.black
    QA_COLOR_GREEN = colors.HexColor("#08954c")
    QA_COLOR_RED = colors.HexColor("#C00000")
    QA_COLOR_RED_ERROR = colors.HexColor("#D32F2F")
    QA_COLOR_DIVIDER = colors.HexColor("#B3AFAF")
    QA_COLOR_GRID = colors.HexColor("#D9D9D9")
    QA_COLOR_ALT_ROW = colors.HexColor("#F5F5F5")
    QA_COLOR_FAILED_BG = colors.HexColor("#FDECEC")
    QA_COLOR_LIGHT_GREY = colors.lightgrey
    QA_COLOR_GREY = colors.grey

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
    QA_HEADER_LABEL_VERSION_X = 300
    QA_HEADER_LABEL_PHASE_X = 370
    QA_HEADER_VALUE_PROJECT_X = 80
    QA_HEADER_VALUE_VERSION_X = 343
    QA_HEADER_VALUE_PHASE_X = 405
    QA_HEADER_VALUE_FONT_SIZE = 11

    QA_HEADER_TITLE_TEXT = "ILS BIM MODEL QUALITY & VALIDATION REPORT"
    QA_HEADER_LABEL_PROJECT = "Project:"
    QA_HEADER_LABEL_VERSION = "Version:"
    QA_HEADER_LABEL_PHASE = "Phase:"
    QA_HEADER_LABEL_DATE = "Date:"
    QA_HEADER_DATE_FORMAT = "%Y-%m-%d"
    QA_HEADER_DATE_RIGHT_PADDING = 30

    QA_PAGE_BACKGROUND_COLOR = QA_COLOR_WHITE
    QA_HEADER_TEXT_COLOR = QA_COLOR_WHITE
    QA_HEADER_BANNER_COLOR = QA_COLOR_GREEN

    QA_REPORT_LEFT_MARGIN = 40
    QA_REPORT_RIGHT_MARGIN = 40
    QA_REPORT_TOP_MARGIN = 100
    QA_REPORT_BOTTOM_MARGIN = 40

    # QA compliance section 
    QA_COMPLIANCE_SECTION_ENABLED = True
    QA_COMPLIANCE_CATEGORY_LABEL = "QA pass compliance by category"
    QA_COMPLIANCE_MODEL_LABEL = "Model QA compliance"
    QA_COMPLIANCE_FONT_NAME = "Lucida-Sans-Unicode"
    QA_COMPLIANCE_FONT_TTF = "l_10646.ttf"
    QA_COMPLIANCE_FONT_FALLBACK = "Helvetica"
    QA_COMPLIANCE_FONT_SIZE = 8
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
    QA_COMPLIANCE_DIVIDER_COLOR = QA_COLOR_DIVIDER
    QA_COMPLIANCE_VERTICAL_DIVIDER_COLOR = QA_COLOR_RED
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_COLOR = QA_COLOR_GREEN
    QA_COMPLIANCE_LABELS_TO_DIVIDER_SPACER = 2
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_HEIGHT = 3
    QA_COMPLIANCE_HORIZONTAL_DIVIDER_SIDE_INSET = 0
    QA_COMPLIANCE_SECTION_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), QA_COMPLIANCE_TABLE_CELL_LEFT_PADDING),
        ("RIGHTPADDING", (0, 0), (-1, -1), QA_COMPLIANCE_TABLE_CELL_RIGHT_PADDING),
        ("TOPPADDING", (0, 0), (-1, -1), QA_COMPLIANCE_TABLE_CELL_TOP_PADDING),
        ("BOTTOMPADDING", (0, 0), (-1, -1), QA_COMPLIANCE_TABLE_CELL_BOTTOM_PADDING),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEAFTER", (1, 0), (1, -1), QA_COMPLIANCE_VERTICAL_DIVIDER_WIDTH, QA_COMPLIANCE_VERTICAL_DIVIDER_COLOR),
        ("SPAN", (2, 0), (2, -1)),
    ]
    QA_COMPLIANCE_LABELS_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("FONTSIZE", (0, 0), (-1, -1), QA_COMPLIANCE_LABEL_FONT_SIZE),
        ("ALIGN", (0, 0), (0, 0), "LEFT"),
        ("ALIGN", (2, 0), (2, 0), "RIGHT"),
    ]

    QA_COMPLIANCE_PROGRESS_WIDTH = 70
    QA_COMPLIANCE_PROGRESS_HEIGHT = 12
    QA_COMPLIANCE_PROGRESS_X_OFFSET = 24
    QA_COMPLIANCE_PROGRESS_TEXT_GAP = 8
    QA_COMPLIANCE_PROGRESS_TEXT_WIDTH = 20
    QA_COMPLIANCE_PROGRESS_TEXT_SIZE = 9
    QA_COMPLIANCE_PROGRESS_BORDER_WIDTH = 0.5

    QA_COMPLIANCE_RING_SIZE = 100
    QA_COMPLIANCE_RING_THICKNESS = 10
    QA_COMPLIANCE_RING_TEXT_SIZE = 20
    QA_COMPLIANCE_RING_TEXT_Y_OFFSET = 5

    QA_COMPLIANCE_GREEN = QA_COLOR_GREEN
    QA_COMPLIANCE_RED = QA_COLOR_RED
    QA_COMPLIANCE_WHITE = QA_COLOR_WHITE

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
    QA_RESULTS_SEVERITY_ORDER = (
        QA_SEVERITY_LABEL_BLOCKER,
        QA_SEVERITY_LABEL_MAJOR,
        QA_SEVERITY_LABEL_MINOR,
        QA_SEVERITY_LABEL_WARNING,
    )
    QA_RESULTS_SEVERITY_DISPLAY = {
        QA_SEVERITY_LABEL_BLOCKER: "Blocker",
        QA_SEVERITY_LABEL_MAJOR: "Major",
        QA_SEVERITY_LABEL_MINOR: "Minor",
        QA_SEVERITY_LABEL_WARNING: "Warning",
    }
    QA_STATS_FAILED_KEY = "failed"
    QA_STATS_PASSED_KEY = "passed"
    QA_STATS_TOTAL_KEY = "total"

    QA_RESULTS_SECTION_SPACER_BEFORE = 8
    QA_RESULTS_SECTION_SPACER_AFTER = 8
    QA_RESULTS_LABELS_TO_DIVIDER_SPACER = 1
    QA_RESULTS_TABLE_COL_WIDTHS = (235, 6, 234)
    QA_RESULTS_CONTENT_COL_WIDTHS = (235, 234)
    QA_RESULTS_RIGHT_ROW_COL_WIDTHS = (85, 140, 24)
    QA_RESULTS_PROGRESS_WIDTH = 90
    QA_RESULTS_PROGRESS_HEIGHT = 14
    QA_RESULTS_PROGRESS_X_OFFSET = 20
    QA_RESULTS_PROGRESS_TEXT_GAP = 8
    QA_RESULTS_PROGRESS_TEXT_WIDTH = 20
    QA_RESULTS_PROGRESS_TEXT_SIZE = 10
    QA_RESULTS_PROGRESS_BORDER_WIDTH = 0.5
    QA_RESULTS_ROW_TOP_PADDING = 1
    QA_RESULTS_ROW_BOTTOM_PADDING = 2
    QA_RESULTS_TABLE_CELL_TOP_PADDING = 2
    QA_RESULTS_TABLE_CELL_BOTTOM_PADDING = 2
    QA_RESULTS_VERTICAL_DIVIDER_WIDTH = 1
    QA_RESULTS_VERTICAL_DIVIDER_COLOR = QA_COLOR_RED
    QA_RESULTS_HORIZONTAL_DIVIDER_WIDTH = 1
    QA_RESULTS_HORIZONTAL_DIVIDER_COLOR = QA_COLOR_GREEN
    QA_RESULTS_HORIZONTAL_DIVIDER_HEIGHT = 3
    QA_RESULTS_HORIZONTAL_DIVIDER_SIDE_INSET = 0
    QA_RESULTS_SECTION_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), QA_RESULTS_TABLE_CELL_TOP_PADDING),
        ("BOTTOMPADDING", (0, 0), (-1, -1), QA_RESULTS_TABLE_CELL_BOTTOM_PADDING),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEAFTER", (0, 0), (0, 0), QA_RESULTS_VERTICAL_DIVIDER_WIDTH, QA_RESULTS_VERTICAL_DIVIDER_COLOR),
    ]
    QA_RESULTS_LEFT_CONTENT_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]
    QA_RESULTS_RIGHT_ROW_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), QA_RESULTS_ROW_TOP_PADDING),
        ("BOTTOMPADDING", (0, 0), (-1, -1), QA_RESULTS_ROW_BOTTOM_PADDING),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    QA_RESULTS_RIGHT_CONTENT_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    QA_RESULTS_LABELS_TABLE_STYLE = [
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (0, 0), "LEFT"),
        ("ALIGN", (2, 0), (2, 0), "LEFT"),
    ]
    QA_RESULTS_TABLE_SPACER_AFTER_DIVIDER = 0
    QA_RESULTS_LIST_TABLE_HEADERS = (
        "Check ID",
        "Name",
        "Severity",
        "Result",
        "Element Count",
    )
    QA_RESULTS_LIST_CHECK_NAME_OVERRIDES = {
        8: "All quantities are positive and non-zero",
        14: "Model element name defined",
    }
    QA_RESULTS_TOTAL_ELEMENTS_LABEL = "Total IFC Element Evaluated"
    QA_RESULTS_TOTAL_ELEMENTS_VALUE_FORMAT = "{count}"
    QA_RESULTS_TOTAL_ELEMENTS_TEXT_FORMAT = "Total IFC Element Evaluated: {count}"
    QA_RESULTS_LIST_TABLE_COL_WIDTHS = (48, 228, 70, 55, 74)
    QA_RESULTS_LIST_HEADER_BACKGROUND = QA_COLOR_GREEN
    QA_RESULTS_LIST_ROW_BACKGROUND = QA_COLOR_WHITE
    QA_RESULTS_LIST_ALT_ROW_BACKGROUND = QA_COLOR_ALT_ROW
    QA_RESULTS_LIST_HEADER_TEXT_COLOR = QA_COLOR_BLACK
    QA_RESULTS_LIST_GRID_COLOR = QA_COLOR_GRID
    QA_RESULTS_LIST_BODY_TEXT_COLOR = QA_COLOR_BLACK
    QA_RESULTS_LIST_FONT_SIZE = 9
    QA_RESULTS_LIST_HEADER_BOTTOM_PADDING = 6
    QA_RESULTS_LIST_BODY_BOTTOM_PADDING = 5
    QA_RESULTS_LIST_TABLE_STYLE = [
        ("BACKGROUND", (0, 0), (-1, 0), QA_RESULTS_LIST_HEADER_BACKGROUND),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [QA_RESULTS_LIST_ROW_BACKGROUND, QA_RESULTS_LIST_ALT_ROW_BACKGROUND]),
        ("TEXTCOLOR", (0, 0), (-1, 0), QA_RESULTS_LIST_HEADER_TEXT_COLOR),
        ("TEXTCOLOR", (0, 1), (-1, -1), QA_RESULTS_LIST_BODY_TEXT_COLOR),
        ("GRID", (0, 0), (-1, -1), 0.5, QA_RESULTS_LIST_GRID_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (4, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, 0), QA_RESULTS_LIST_HEADER_BOTTOM_PADDING),
        ("BOTTOMPADDING", (0, 1), (-1, -1), QA_RESULTS_LIST_BODY_BOTTOM_PADDING),
        ("FONTSIZE", (0, 0), (-1, -1), QA_RESULTS_LIST_FONT_SIZE),
    ]
    QA_RESULTS_RESULT_PASS = "Pass"
    QA_RESULTS_RESULT_FAIL = "Fail"
    QA_RESULTS_FAILED_STATUS_ENABLED = True
    QA_RESULTS_FAILED_STATUS_BORDER_COLOR = QA_COLOR_GREEN
    QA_RESULTS_FAILED_STATUS_BORDER_WIDTH = 0.5
    QA_RESULTS_FAILED_STATUS_OUTER_BACKGROUND = QA_COLOR_FAILED_BG
    QA_RESULTS_FAILED_STATUS_OUTER_PADDING = 20
    QA_RESULTS_FAILED_STATUS_INNER_BACKGROUND = QA_COLOR_WHITE
    QA_RESULTS_FAILED_STATUS_INNER_BORDER_COLOR = QA_COLOR_RED_ERROR
    QA_RESULTS_FAILED_STATUS_INNER_BORDER_WIDTH = 1
    QA_RESULTS_FAILED_STATUS_TITLE = "Status: QA validation failed"
    QA_RESULTS_FAILED_STATUS_REASON_LABEL = "Reason"
    QA_RESULTS_FAILED_STATUS_EMPTY_REASON = "No failure reason provided"
    QA_RESULTS_FAILED_STATUS_SPACER_BEFORE = 2
    QA_RESULTS_FAILED_STATUS_CELL_PADDING = 2
    QA_RESULTS_FAILED_STATUS_FONT_SIZE = 9
    QA_RESULTS_FAILED_STATUS_TEXT_COLOR = QA_COLOR_RED_ERROR
    QA_RESULTS_FAILED_STATUS_INNER_TABLE_STYLE = [
        ("BACKGROUND", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_INNER_BACKGROUND),
        ("BOX", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_INNER_BORDER_WIDTH, QA_RESULTS_FAILED_STATUS_INNER_BORDER_COLOR),
        ("LEFTPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_CELL_PADDING),
        ("RIGHTPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_CELL_PADDING),
        ("TOPPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_CELL_PADDING),
        ("BOTTOMPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_CELL_PADDING),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    QA_RESULTS_FAILED_STATUS_OUTER_TABLE_STYLE = [
        ("BACKGROUND", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_OUTER_BACKGROUND),
        ("BOX", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_BORDER_WIDTH, QA_RESULTS_FAILED_STATUS_BORDER_COLOR),
        ("LEFTPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
        ("RIGHTPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
        ("TOPPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
        ("BOTTOMPADDING", (0, 0), (-1, -1), QA_RESULTS_FAILED_STATUS_OUTER_PADDING),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]

    # Status box (Pass / Pass with Warning / Fail)
    QA_RESULTS_STATUS_BOX_ENABLED = True
    QA_RESULTS_STATUS_FAILED_TITLE = "Status: QA Validation Failed"
    QA_RESULTS_STATUS_FAILED_REASON_LABEL = "Reason"
    QA_RESULTS_STATUS_FAILED_TEXT_COLOR = QA_COLOR_RED_ERROR
    QA_RESULTS_STATUS_FAILED_INNER_BORDER_COLOR = QA_COLOR_RED_ERROR
    QA_RESULTS_STATUS_FAILED_OUTER_BACKGROUND = QA_COLOR_FAILED_BG

    QA_RESULTS_STATUS_PASSED_WITH_WARNING_TITLE = "Status: QA Validation Passed With Warning"
    QA_RESULTS_STATUS_PASSED_WITH_WARNING_NOTE_LABEL = "Note"
    QA_RESULTS_STATUS_PASSED_WITH_WARNING_NOTE_TEXT = "Minor and warning issues were detected and should be reviewed for improved model quality."
    QA_RESULTS_STATUS_PASSED_WITH_WARNING_TEXT_COLOR = QA_COLOR_BLACK
    QA_RESULTS_STATUS_PASSED_WITH_WARNING_INNER_BORDER_COLOR = QA_COLOR_GREEN
    QA_RESULTS_STATUS_PASSED_WITH_WARNING_OUTER_BACKGROUND = QA_COLOR_ALT_ROW

    QA_RESULTS_STATUS_PASSED_TITLE = "Status: QA Validation Passed"
    QA_RESULTS_STATUS_PASSED_NOTE_LABEL = "Note"
    QA_RESULTS_STATUS_PASSED_NOTE_TEXT = "No issues were detected."
    QA_RESULTS_STATUS_PASSED_TEXT_COLOR = QA_COLOR_BLACK
    QA_RESULTS_STATUS_PASSED_INNER_BORDER_COLOR = QA_COLOR_GREEN
    QA_RESULTS_STATUS_PASSED_OUTER_BACKGROUND = QA_COLOR_ALT_ROW

    # Failed elements page
    QA_FAILED_ELEMENTS_PAGE_ENABLED = True
    QA_FAILED_ELEMENTS_PAGE_TITLE = "Failed Model Elements"
    QA_FAILED_ELEMENTS_PAGE_TITLE_SPACER = 12
    QA_FAILED_ELEMENTS_PAGE_EMPTY_TEXT = "No failed model elements to display."

    # Report context keys (header values)
    QA_CTX_PROJECT_KEY = "project"
    QA_CTX_VERSION_KEY = "version"
    QA_CTX_PHASE_KEY = "phase"
    QA_CTX_TOTAL_ELEMENT_COUNT_KEY = "total_element_count"

    QA_RESULTS_TITLE_FONT_SIZE = 8
    QA_RESULTS_SUBTITLE_FONT_SIZE = 8
    QA_RESULTS_SEVERITY_FONT_SIZE = 8
    QA_RESULTS_VALUE_FONT_SIZE = 8
    QA_RESULTS_LABEL_SPACER = 2
    QA_RESULTS_DONUT_SPACER = 2

    QA_RESULTS_DONUT_SIZE = 120
    QA_RESULTS_DONUT_THICKNESS = 30
    QA_RESULTS_DONUT_LABEL_RING_SCALE = 0.62
    QA_RESULTS_DONUT_LABEL_Y_OFFSET = 3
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
    QA_TABLE_HEADER_BACKGROUND = QA_COLOR_GREEN
    QA_TABLE_GRID_COLOR = QA_COLOR_LIGHT_GREY

    # Spacing
    QA_TITLE_SPACER_HEIGHT = 20
    QA_SEVERITY_SPACER_HEIGHT = 30
    QA_CATEGORY_SPACER_HEIGHT = 5
    QA_AFTER_SEVERITY_EMPTY_SPACER_HEIGHT = 10
    QA_AFTER_CATEGORY_TABLE_SPACER_HEIGHT = 5

    # Table style
    QA_TableStyle = [
            ("BACKGROUND", (0, 0), (-1, 0), QA_COLOR_LIGHT_GREY),
            ("TEXTCOLOR", (0, 0), (-1, 0), QA_COLOR_BLACK),
            ("GRID", (0, 0), (-1, -1), 0.5, QA_COLOR_GREY),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), QA_TABLE_FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), QA_TABLE_FONT_SIZE),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("WORDWRAP", (0, 0), (-1, -1), "CJK"),
            ("LEFTPADDING", (0, 0), (-1, -1), QA_TABLE_LEFT_PADDING),
    ]

    # QA report assets
    QA_LOGO_PATH = os.path.join(os.getcwd(), "BIM", "report", "assets", "logo.png")

REPORT_FILE_PATH = Config.REPORT_FILE_PATH
