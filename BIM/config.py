import os
class Config:
    # IFC_FILE_PATH = os.getcwd() + "/BIM/models/test.ifc"
    IFC_FILE_PATH = os.getcwd() + "/BIM/models/ANR_AR_CON_20261202_CIL_T2_v1.ifc"
    SUPPORTED_IFC_CLASSES = frozenset({
    "IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow",
    })
