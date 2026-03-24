import logging
import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from ..utility.getters import BIMGetters
from .extraction import build_qto_report


qto_router = APIRouter(prefix="/bim/qto", tags=["QTO"])
logger = logging.getLogger(__name__)

"""
Build and return a quantity take-off report from uploaded IFC.
"""

@qto_router.post("/report")
async def report(file: UploadFile = File(...)):
    route_path = f"{qto_router.prefix}/report"
    temp_path = ""

    try:
        contents = await file.read()
        if not contents:
            logger.error("Empty upload received at route=%s", route_path)
            raise HTTPException(status_code=400, detail="File must not be empty.")

        suffix = os.path.splitext(file.filename or "")[1] or ".ifc"
        if suffix.lower() != ".ifc":
            logger.error("Unsupported file extension '%s' at route=%s", suffix, route_path)
            raise HTTPException(status_code=400, detail="Only .ifc files are supported.")

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            temp_path = tmp.name

        try:
            ifc_model = BIMGetters.load_ifc_model(temp_path)
        except Exception as parse_error:
            logger.exception("Failed to parse IFC at route=%s: %s", route_path, parse_error)
            raise HTTPException(status_code=400, detail=f"Invalid IFC file: {parse_error}") from parse_error

        elements = BIMGetters(ifc_model).list_elements_and_print_names()
        if elements is None:
            logger.error("No elements returned for IFC upload at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Failed to extract elements from IFC model.")

        rows, totals = build_qto_report(elements)
        return JSONResponse(
            {
                "message": "QTO report generated successfully.",
                "filename": file.filename,
                "rows": rows,
                "totals": totals,
            }
        )

    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Unexpected QTO error at route=%s: %s", route_path, error)
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while generating QTO report: {error}",
        ) from error
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as cleanup_error:
                logger.warning("Failed to remove temporary IFC file '%s': %s", temp_path, cleanup_error)
