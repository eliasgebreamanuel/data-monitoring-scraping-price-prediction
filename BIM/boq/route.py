import os
import tempfile
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from ..config import Config as cfg
from ..report.boq_report import BOQReport
from ..utility.getters import BIMGetters
from ..utility.logger import get_logger
from utility.minio_client import upload_file_to_minio
from Project.utility import setters as project_setters


boq_router = APIRouter(prefix=cfg.BOQ_ROUTE_PREFIX, tags=[cfg.BOQ_ROUTE_TAG])
logger = get_logger(__name__)


def _resolve_header(headers, header_keys: tuple[str, ...], default: str = cfg.BOQ_EMPTY_TEMP_PATH) -> str:
    for header_key in header_keys:
        value = headers.get(header_key)
        if value:
            return value
    return default


@boq_router.post(cfg.BOQ_REPORT_ENDPOINT)
async def report(request: Request, file: UploadFile = File(...)):
    route_path = cfg.BOQ_REPORT_ROUTE_PATH
    temp_path = cfg.BOQ_EMPTY_TEMP_PATH

    try:
        logger.info(cfg.BOQ_LOG_INFO_REQUEST_RECEIVED, route_path, file.filename or cfg.BOQ_MISSING_FILENAME_LABEL)

        contents = await file.read()
        if not contents:
            logger.error(cfg.BOQ_LOG_ERROR_EMPTY_UPLOAD, route_path)
            raise HTTPException(status_code=cfg.BOQ_STATUS_BAD_REQUEST, detail=cfg.BOQ_INVALID_UPLOAD_DETAIL)

        suffix = os.path.splitext(file.filename or cfg.BOQ_EMPTY_TEMP_PATH)[1] or cfg.BOQ_UPLOAD_FILE_EXTENSION
        if suffix.lower() != cfg.BOQ_UPLOAD_FILE_EXTENSION:
            logger.error(cfg.BOQ_LOG_ERROR_UNSUPPORTED_EXTENSION, suffix, route_path)
            raise HTTPException(status_code=cfg.BOQ_STATUS_BAD_REQUEST, detail=cfg.BOQ_UNSUPPORTED_EXTENSION_DETAIL)

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            temp_path = tmp.name

        try:
            ifc_model = BIMGetters.load_ifc_model(temp_path)
        except Exception as parse_error:
            logger.exception(cfg.BOQ_LOG_ERROR_PARSE_IFC, route_path, parse_error)
            raise HTTPException(status_code=cfg.BOQ_STATUS_BAD_REQUEST, detail=cfg.BOQ_INVALID_IFC_DETAIL_TEMPLATE.format(error=parse_error)) from parse_error

        elements = BIMGetters(ifc_model).list_elements_and_print_names()
        if elements is None:
            logger.error(cfg.BOQ_LOG_ERROR_NO_ELEMENTS, route_path)
            raise HTTPException(status_code=cfg.BOQ_STATUS_INTERNAL_ERROR, detail=cfg.BOQ_NO_ELEMENTS_DETAIL)

        uploaded_filename = file.filename or cfg.BOQ_EMPTY_TEMP_PATH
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
            cfg.BOQ_CONTEXT_PROJECT_KEY: _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_PROJECT_KEYS, filename_stem),
            cfg.BOQ_CONTEXT_VERSION_KEY: _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_VERSION_KEYS, inferred_version),
            cfg.BOQ_CONTEXT_PHASE_KEY: _resolve_header(request.headers, cfg.BOQ_REQUEST_HEADER_PHASE_KEYS, inferred_phase),
            cfg.BOQ_CONTEXT_COUNTRY_KEY: BIMGetters(ifc_model).get_model_country() or cfg.BOQ_EMPTY_TEMP_PATH,
        }

        report = BOQReport(context=report_context)
        try:
            pdf_binary = report.generate_pdf_report(elements)
        except Exception as error:
            logger.exception(cfg.BOQ_LOG_ERROR_GENERATE_REPORT, route_path, error)
            raise HTTPException(
                status_code=cfg.BOQ_STATUS_INTERNAL_ERROR,
                detail=cfg.BOQ_GENERATE_REPORT_DETAIL_TEMPLATE.format(error=error),
            ) from error

        if not pdf_binary:
            logger.error(cfg.BOQ_LOG_ERROR_EMPTY_REPORT, route_path)
            raise HTTPException(status_code=cfg.BOQ_STATUS_INTERNAL_ERROR, detail=cfg.BOQ_EMPTY_REPORT_DETAIL)

        # Attempt to upload the original IFC to MinIO and save URL to project.bim_model
        try:
            try:
                object_name = os.path.basename(temp_path)
                minio_url = upload_file_to_minio(temp_path, object_name=object_name)
            except Exception as upload_err:
                logger.warning("MinIO upload skipped/failed: %s", upload_err)
                minio_url = None

            # Save URL to project if a project UUID header was provided
            project_uuid_header = request.headers.get("x-project-uuid") or request.headers.get("x-project")
            if minio_url and project_uuid_header:
                try:
                    proj_uuid = UUID(project_uuid_header)
                    try:
                        project_setters.update_project(proj_uuid, {"bim_model": minio_url})
                    except Exception as db_err:
                        logger.warning("Failed to save bim_model URL to project %s: %s", proj_uuid, db_err)
                except Exception:
                    logger.warning("Invalid project UUID header provided: %s", project_uuid_header)
        except Exception:
            # Non-fatal: do not block response if upload/save fails
            logger.exception("Unexpected error during MinIO upload or project update")

        return Response(
            content=pdf_binary,
            media_type=cfg.BOQ_PDF_MEDIA_TYPE,
            headers={"Content-Disposition": cfg.BOQ_PDF_CONTENT_DISPOSITION},
        )

    except HTTPException:
        raise
    except Exception as error:
        logger.exception(cfg.BOQ_LOG_ERROR_UNEXPECTED, route_path, error)
        raise HTTPException(
            status_code=cfg.BOQ_STATUS_INTERNAL_ERROR,
            detail=cfg.BOQ_UNEXPECTED_ERROR_DETAIL_TEMPLATE.format(error=error),
        ) from error
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as cleanup_error:
                logger.warning(cfg.BOQ_LOG_WARNING_CLEANUP, temp_path, cleanup_error)
