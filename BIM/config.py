import os
class Config:
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/test.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261202_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261702_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/Anna_Rossi _AR_CON_20260223_V01.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_CON_AR_20260227_v1.1.ifc"

    # Valid ifc filename model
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
    

