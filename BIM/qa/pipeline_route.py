import json
import logging
import os
import tempfile
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from .task_handler import TaskHandler
from ..config import Config as cfg
from ..report.boq_report import BOQReport
from ..report.qa_report import QAReport
from ..report.qto_report import QTOReport
from ..utility.getters import BIMGetters


qa_pipeline_router = APIRouter(prefix="/bim/qa", tags=["QA"])
logger = logging.getLogger(__name__)


def _normalize_phase_code(raw_phase: str) -> str:
    """Normalize phase inputs (e.g. 'con', 'Cons') to known IFC phase codes."""
    logger.info(
        "method call: %s",
        {
            "class_name": "pipeline_route",
            "method_name": "_normalize_phase_code",
            "args": {"raw_phase": raw_phase},
        },
    )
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


def _has_failed_qa_checks(qa_data) -> bool:
    logger.info(
        "method call: %s",
        {
            "class_name": "pipeline_route",
            "method_name": "_has_failed_qa_checks",
            "args": {"qa_data_type": type(qa_data).__name__},
        },
    )
    try:
        def _walk(node) -> bool:
            if isinstance(node, dict):
                if (
                    cfg.QA_CHECK_IS_SUCCESSFUL_KEY in node
                    and node.get(cfg.QA_CHECK_IS_SUCCESSFUL_KEY) is False
                ):
                    return True
                return any(_walk(value) for value in node.values())

            if isinstance(node, list):
                return any(_walk(item) for item in node)

            return False

        return _walk(qa_data)
    except Exception as error:
        logger.exception("Error in _has_failed_qa_checks: %s", error)
        raise


def _save_report_file(filename: str, pdf_binary: bytes) -> str:
    logger.info(
        "method call: %s",
        {
            "class_name": "pipeline_route",
            "method_name": "_save_report_file",
            "args": {"filename": filename, "size": len(pdf_binary) if pdf_binary else 0},
        },
    )
    try:
        os.makedirs(tempfile.gettempdir(), exist_ok=True)
        safe_filename = os.path.basename(filename)
        fd, file_path = tempfile.mkstemp(prefix="bim_report_", suffix=f"_{safe_filename}")
        os.close(fd)

        with open(file_path, "wb") as report_file:
            report_file.write(pdf_binary)

        return file_path
    except Exception as error:
        logger.exception("Error in _save_report_file: %s", error)
        raise


def _resolve_report_context(request: Request, uploaded_filename: str) -> dict:
    logger.info(
        "method call: %s",
        {
            "class_name": "pipeline_route",
            "method_name": "_resolve_report_context",
            "args": {"uploaded_filename": uploaded_filename},
        },
    )
    try:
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

        header_phase = request.headers.get("x-phase") or request.headers.get("phase") or ""
        resolved_phase = _normalize_phase_code(header_phase) or inferred_phase

        return {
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
            "phase": resolved_phase,
        }
    except Exception as error:
        logger.exception("Error in _resolve_report_context: %s", error)
        raise


@qa_pipeline_router.post("/check-and-generate")
async def check_and_generate(request: Request, file: UploadFile = File(...)):
    route_path = f"{qa_pipeline_router.prefix}/check-and-generate"
    logger.info(
        "method call: %s",
        {
            "class_name": "pipeline_route",
            "method_name": "check_and_generate",
            "args": {"route_path": route_path, "filename": file.filename if file else None},
        },
    )
    temp_path = ""
    generated_paths: list[str] = []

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

        uploaded_filename = file.filename or ""
        report_context = _resolve_report_context(request, uploaded_filename)

        task_handler = TaskHandler(ifc_model_path=temp_path)
        qa_data = task_handler.run_and_print()
        if qa_data is None:
            logger.error("QA data generation failed at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Failed to generate QA data.")

        qa_report = QAReport(context=report_context)
        qa_pdf_binary = qa_report.generate_pdf_report(qa_data, context=report_context)
        if not qa_pdf_binary:
            logger.error("Generated empty QA report at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Generated QA report is empty.")

        qa_file_path = _save_report_file("qa_report.pdf", qa_pdf_binary)
        generated_paths.append(qa_file_path)

        if _has_failed_qa_checks(qa_data):
            with open(qa_file_path, "rb") as qa_file:
                qa_file_binary = qa_file.read()

            return Response(
                content=qa_file_binary,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": 'attachment; filename="qa_report.pdf"',
                    "X-Response-JSON": json.dumps(
                        {
                            "message": "The model failed QA checks.",
                            "report": "qa_report.pdf",
                        }
                    ),
                },
            )

        ifc_model = BIMGetters.load_ifc_model(temp_path)
        elements = BIMGetters(ifc_model).list_elements_and_print_names()
        if elements is None:
            logger.error("No elements returned for IFC upload at route=%s", route_path)
            raise HTTPException(
                status_code=500,
                detail="Failed to extract elements from IFC model.",
            )

        qto_report = QTOReport(context=report_context)
        qto_pdf_binary = qto_report.generate_pdf_report(elements)
        if not qto_pdf_binary:
            logger.error("Generated empty QTO report at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Generated QTO report is empty.")
        qto_file_path = _save_report_file("qto_report.pdf", qto_pdf_binary)
        generated_paths.append(qto_file_path)

        boq_report = BOQReport(context=report_context)
        boq_pdf_binary = boq_report.generate_pdf_report(elements)
        if not boq_pdf_binary:
            logger.error("Generated empty BOQ report at route=%s", route_path)
            raise HTTPException(status_code=500, detail="Generated BOQ report is empty.")
        boq_file_path = _save_report_file("boq_report.pdf", boq_pdf_binary)
        generated_paths.append(boq_file_path)

        zip_buffer = BytesIO()
        with ZipFile(zip_buffer, "w", ZIP_DEFLATED) as archive:
            archive.write(qa_file_path, arcname="qa_report.pdf")
            archive.write(qto_file_path, arcname="qto_report.pdf")
            archive.write(boq_file_path, arcname="boq_report.pdf")

        return Response(
            content=zip_buffer.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": 'attachment; filename="bim_reports.zip"',
                "X-Response-JSON": json.dumps(
                    {
                        "message": "The model passed QA checks and QTO and BOQ reports were generated.",
                        "reports": ["qa_report.pdf", "qto_report.pdf", "boq_report.pdf"],
                    }
                ),
            },
        )

    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Unexpected error at route=%s: %s", route_path, error)
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while processing QA/QTO/BOQ generation: {error}",
        ) from error
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as cleanup_error:
                logger.warning(
                    "Failed to remove temporary IFC file '%s': %s",
                    temp_path,
                    cleanup_error,
                )
        for generated_path in generated_paths:
            if generated_path and os.path.exists(generated_path):
                try:
                    os.remove(generated_path)
                except Exception as cleanup_error:
                    logger.warning(
                        "Failed to remove generated report file '%s': %s",
                        generated_path,
                        cleanup_error,
                    )
