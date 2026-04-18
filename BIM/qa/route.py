import logging

from fastapi import APIRouter, Request, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, Response

from .task_handler import TaskHandler
from ..report.qa_report import QAReport
from ..config import Config as cfg

qa_router = APIRouter(prefix="/bim/qa", tags=["QA"])
logger = logging.getLogger(__name__)


def _normalize_phase_code(raw_phase: str) -> str:
    """Normalize phase inputs (e.g. 'con', 'Cons') to known IFC phase codes."""
    logger.info("%s.%s called with args=%s", "route", "_normalize_phase_code", {"raw_phase": raw_phase})
    try:
        if not raw_phase:
            return ""

        normalized = str(raw_phase).strip().upper()
        if not normalized:
            return ""

        if normalized in cfg.IFC_PHASES:
            return normalized

        for phase_code in cfg.IFC_PHASES:
            if normalized.startswith(phase_code):
                return phase_code

        return normalized
    except Exception as error:
        logger.exception("Error in _normalize_phase_code: %s", error)
        raise


@qa_router.post("/")
async def qa_root(request: Request):
    """
    Expects JSON payload and returns confirmation.
    """
    logger.info("%s.%s called with args=%s", "route", "qa_root", {"path": str(request.url.path)})
    try:
        data = await request.json()
        return JSONResponse({"message": "Received QA POST request.", "payload": data})
    except Exception as error:
        logger.exception("Error in qa_root: %s", error)
        raise HTTPException(status_code=500, detail=f"Unexpected error in qa_root: {error}") from error


@qa_router.post("/check")
async def check(request: Request, file: UploadFile = File(...)):
    """
    Runs the QA task handler and returns the generated PDF report as a
    binary response. 
    """
    route_path = f"{qa_router.prefix}/check"
    logger.info(
        "%s.%s called with args=%s",
        "route",
        "check",
        {"route_path": route_path, "filename": file.filename if file else None},
    )

    try:
        contents = await file.read()
        if not contents:
            logger.error("Empty upload received at route=%s", route_path)
            raise HTTPException(
                status_code=400,
                detail="File must not be empty.",
            )

        # Persist uploaded IFC to a temporary file so that all
        # downstream checks operate on THIS model.
        import tempfile, os
        suffix = os.path.splitext(file.filename or "")[1] or ".ifc"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        uploaded_filename = file.filename or ""
        filename_stem = os.path.splitext(uploaded_filename)[0]
        filename_parts = filename_stem.split("_") if filename_stem else []
        inferred_phase = ""
        for part in filename_parts:
            phase_candidate = _normalize_phase_code(part)
            if phase_candidate in cfg.IFC_PHASES:
                inferred_phase = phase_candidate
                break

        if not inferred_phase and len(filename_parts) > 1:
            inferred_phase = _normalize_phase_code(filename_parts[1])

        inferred_version = ""
        for part in reversed(filename_parts):
            if part.lower().startswith("v") and part[1:].replace(".", "").isdigit():
                inferred_version = part
                break

        header_phase = (
            request.headers.get("x-phase")
            or request.headers.get("phase")
            or ""
        )
        resolved_phase = _normalize_phase_code(header_phase) or inferred_phase

        report_context = {
            "project": (
                request.headers.get("x-project-name")
                or request.headers.get("project-name")
                or request.headers.get("x-project")
                or request.headers.get("project")
                or filename_stem
            ),
            "version": (
                request.headers.get("x-version")
                or request.headers.get("version")
                or inferred_version
            ),
            "phase": (
                resolved_phase
            ),
        }

        task_handler = TaskHandler(ifc_model_path=tmp_path)
        qa_data = task_handler.run_and_print()

        if qa_data is None:
            logger.error("QA data generation failed at route=%s", route_path)
            raise HTTPException(
                status_code=500,
                detail="Failed to generate QA data.",
            )

        report = QAReport(context=report_context)
        try:
            pdf_binary = report.generate_pdf_report(qa_data, context=report_context)
        except (ValueError, TypeError) as validation_error:
            logger.exception(
                "Report validation error at route=%s: %s",
                route_path,
                validation_error,
            )
            raise HTTPException(
                status_code=500,
                detail=f"Invalid QA data for report generation: {validation_error}",
            ) from validation_error
        except Exception as error:
            logger.exception(
                "Report generation error at route=%s: %s",
                route_path,
                error,
            )
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate QA report: {error}",
            ) from error

        if not pdf_binary:
            logger.error("Generated empty QA report at route=%s", route_path)
            raise HTTPException(
                status_code=500,
                detail="Generated QA report is empty.",
            )

        return Response(
            content=pdf_binary,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="qa_report.pdf"'
            },
        )

    except HTTPException:
        raise
    except Exception as error:
        logger.exception(
            "Unexpected error at route=%s: %s",
            route_path,
            error,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while processing QA check: {error}",
        ) from error
