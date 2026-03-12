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

    # Table layout
    QA_TABLE_COL_HEADERS = ("No.", "Element Name", "Element ID", "Global ID", "Issue Detected")
    QA_TABLE_COL_WIDTHS = (25, 195, 80, 130, 140)
    QA_TABLE_FONT_NAME = "Times-Roman"  
    QA_TABLE_FONT_SIZE = 11
    QA_TABLE_LEFT_PADDING = 18
    QA_TABLE_HEADER_BACKGROUND = "lightgrey"
    QA_TABLE_GRID_COLOR = "grey"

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

REPORT_FILE_PATH = Config.REPORT_FILE_PATH
