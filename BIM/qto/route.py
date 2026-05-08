import logging
import os
import tempfile

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from ..config import Config as cfg
from ..utility.getters import BIMGetters
from ..report.qto_report import QTOReport


qto_router = APIRouter(prefix="/bim/qto", tags=["QTO"])
logger = logging.getLogger(__name__)

"""
Build and return a quantity take-off report from uploaded IFC.
"""


def _resolve_header(headers, header_keys: tuple[str, ...], default: str = "") -> str:
    for header_key in header_keys:
        value = headers.get(header_key)
        if value:
            return value
    return default


@qto_router.post("/report")
async def report(request: Request, file: UploadFile = File(...)):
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

        uploaded_filename = file.filename or ""
        filename_stem = os.path.splitext(uploaded_filename)[0]
        filename_parts = filename_stem.split(cfg.BOQ_FILENAME_SEPARATOR) if filename_stem else []
        inferred_phase = ""
        for part in filename_parts:
            normalized_part = str(part).strip().upper()
            if normalized_part in cfg.IFC_PHASES:
                inferred_phase = normalized_part
                break

        if not inferred_phase and len(filename_parts) > 1:
            inferred_phase = str(filename_parts[1]).strip().upper()
        inferred_version = cfg.BOQ_EMPTY_TEMP_PATH
        for part in reversed(filename_parts):
            if part.lower().startswith(cfg.BOQ_VERSION_PREFIX) and part[1:].replace(cfg.BOQ_VERSION_DECIMAL_SEPARATOR, cfg.BOQ_EMPTY_TEMP_PATH).isdigit():
                inferred_version = part
                break

        report_context = {
            # Reuse the BOQ header naming conventions for QTO as well.
            "project": _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_PROJECT_KEYS, filename_stem),
            "version": _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_VERSION_KEYS, inferred_version),
            "phase": _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_PHASE_KEYS, inferred_phase),
        }

        report = QTOReport(context=report_context)
        try:
            pdf_binary = report.generate_pdf_report(elements)
        except Exception as error:
            logger.exception("QTO report generation error at route=%s: %s", route_path, error)
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error while generating QTO report: {error}",
            ) from error

        if not pdf_binary:
            logger.error("Generated empty QTO report at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Generated QTO report is empty.")

        return Response(
            content=pdf_binary,
            media_type="application/pdf",
            headers={'Content-Disposition': 'attachment; filename="qto_report.pdf"'},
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
