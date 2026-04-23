import logging
import re

from fastapi import APIRouter, Request, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, Response

from .task_handler import TaskHandler
from ..report.qa_report import QAReport
from ..config import Config as cfg
from ..utility.getters import BIMGetters

qa_router = APIRouter(prefix="/bim/qa", tags=["QA"])
logger = logging.getLogger(__name__)


def _infer_version_from_filename(filename: str) -> str:
    """
    Infer version token from a model filename (e.g. v1, V02, v1.1).
    """
    logger.info(
        "%s.%s called with args=%s",
        "route",
        "_infer_version_from_filename",
        {"filename": filename},
    )
    try:
        if not filename:
            return ""

        import os

        stem = os.path.splitext(str(filename))[0].strip()
        if not stem:
            return ""

        # Match isolated version-like tokens across delimiters/spacing.
        # Examples: _v1, -V02, " version 1.1 "
        match = re.search(r"(?i)(?<![a-z0-9])(v(?:ersion)?[\s._-]*\d+(?:\.\d+)*)(?![a-z0-9])", stem)
        if match:
            return match.group(1).replace(" ", "")

        return ""
    except Exception as error:
        logger.exception("Error inferring version from filename: %s", error)
        return ""


def _count_unique_elements(raw_elements: list, supported_only: bool) -> int:
    """
    Count unique elements by GlobalId (or Element ID fallback).
    """
    logger.info(
        "%s.%s called with args=%s",
        "route",
        "_count_unique_elements",
        {
            "raw_elements_count": len(raw_elements) if isinstance(raw_elements, list) else None,
            "supported_only": supported_only,
        },
    )
    try:
        unique_keys: set[str] = set()
        for element in raw_elements or []:
            if not isinstance(element, dict):
                continue

            ifc_type = cfg.normalize_ifc_class(element.get("IFC Type"))
            if supported_only and not cfg.is_supported_ifc_class(ifc_type):
                continue

            global_id = str(element.get("GlobalId") or "").strip()
            element_id = element.get("Element ID")

            if global_id:
                unique_keys.add(f"gid:{global_id}")
            elif element_id is not None:
                unique_keys.add(f"eid:{element_id}")

        return len(unique_keys)
    except Exception as error:
        logger.exception("Error counting unique elements: %s", error)
        return 0


def _count_valid_model_elements(ifc_model_path: str) -> int | None:
    """
    Count valid IFC elements from the uploaded model
    """
    logger.info(
        "%s.%s called with args=%s",
        "route",
        "_count_valid_model_elements",
        {"ifc_model_path": ifc_model_path},
    )
    try:
        if not ifc_model_path:
            logger.warning("Empty IFC model path provided for element counting.")
            return None

        ifc_model = BIMGetters.load_ifc_model(ifc_model_path)
        bim_getters = BIMGetters(ifc_model)
        elements = bim_getters.list_elements_and_print_names() or []

        # Rule: total element count must be based on IFC class elements only,
        # independent of QA pass/fail, and must exclude curtain walls and other
        # non-countable classes.
        excluded_ifc_types = {"IfcCurtainWall", cfg.IFC_CLASS_GRID, "IfcRailing"}

        # Primary: count IfcElement instances directly (model truth).
        unique_direct_ids: set[str] = set()
        for element in ifc_model.by_type(cfg.IFC_CLASS_ELEMENT) or []:
            try:
                ifc_type = str(getattr(element, "is_a", lambda: "")() or "").strip()
            except Exception:
                ifc_type = ""

            if ifc_type in excluded_ifc_types:
                continue

            global_id = str(getattr(element, "GlobalId", "") or "").strip()
            if global_id:
                unique_direct_ids.add(f"gid:{global_id}")
            else:
                unique_direct_ids.add(f"eid:{element.id()}")

        if len(unique_direct_ids) > 0:
            return len(unique_direct_ids)

        # Fallback: when IfcElement traversal fails or returns nothing, use the
        # extracted element listing but apply the same IFC type exclusions.
        unique_keys: set[str] = set()
        for el in elements or []:
            if not isinstance(el, dict):
                continue
            ifc_type = cfg.normalize_ifc_class(el.get("IFC Type"))
            if ifc_type in excluded_ifc_types:
                continue
            if not ifc_type or not str(ifc_type).startswith("Ifc"):
                continue
            global_id = str(el.get("GlobalId") or "").strip()
            element_id = el.get("Element ID")
            if global_id:
                unique_keys.add(f"gid:{global_id}")
            elif element_id is not None:
                unique_keys.add(f"eid:{element_id}")

        return len(unique_keys) if unique_keys else 1
    except Exception as error:
        logger.exception("Error counting valid model elements: %s", error)
        return None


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

        inferred_version = _infer_version_from_filename(uploaded_filename)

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

        total_element_count = _count_valid_model_elements(tmp_path)
        if isinstance(total_element_count, int) and total_element_count >= 0:
            report_context[cfg.QA_CTX_TOTAL_ELEMENT_COUNT_KEY] = total_element_count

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
