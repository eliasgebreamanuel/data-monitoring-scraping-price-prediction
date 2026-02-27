import os
class Config:
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/test.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261202_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261702_CIL_T5_v1.ifc"
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/Anna_Rossi _AR_CON_20260223_V01.ifc"
    IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_CON_AR_20260227_v1.1.ifc"
    
    SUPPORTED_IFC_CLASSES = frozenset({
    "IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow","IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })
    VALID_IFC_SCHEMA = "IFC2X3"
    EXCLUDE_BOQ_IFC_CLASSES = frozenset({
    "IfcWallStandardCase","IfcCurtainWall","IfcGrid","IfcRailing"
    })