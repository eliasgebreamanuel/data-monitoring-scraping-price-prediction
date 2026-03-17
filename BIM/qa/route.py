import logging

from fastapi import APIRouter, Request, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, Response

from .task_handler import TaskHandler
from ..report.qa_report import QAReport

qa_router = APIRouter(prefix="/bim/qa", tags=["QA"])
logger = logging.getLogger(__name__)


@qa_router.post("/")
async def qa_root(request: Request):
    """
    Expects JSON payload and returns confirmation.
    """
    data = await request.json()
    return JSONResponse({"message": "Received QA POST request.", "payload": data})


@qa_router.post("/check")
async def check(file: UploadFile = File(...)):
    """
    Runs the QA task handler and returns the generated PDF report as a
    binary response. 
    """
    route_path = f"{qa_router.prefix}/check"

    try:
        contents = await file.read()
        if not contents:
            logger.error("Empty upload received at route=%s", route_path)
            raise HTTPException(
                status_code=400,
                detail="File must not be empty.",
            )

        task_handler = TaskHandler()
        qa_data = task_handler.run_and_print()

        if qa_data is None:
            logger.error("QA data generation failed at route=%s", route_path)
            raise HTTPException(
                status_code=500,
                detail="Failed to generate QA data.",
            )

        report = QAReport()
        try:
            pdf_binary = report.generate_pdf_report(qa_data)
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
