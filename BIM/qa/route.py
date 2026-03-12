from fastapi import APIRouter, Request, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse, Response

from .task_handler import TaskHandler
from ..report.qa_report import QAReport

qa_router = APIRouter(prefix="/bim/qa", tags=["QA"])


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
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(
                status_code=400,
                detail="File must not be empty.",
            )

        task_handler = TaskHandler()
        qa_data = task_handler.run_and_print()

        if qa_data is None:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate QA data.",
            )

        report = QAReport()
        try:
            pdf_binary = report.generate_pdf_report(qa_data)
        except (ValueError, TypeError) as validation_error:
            raise HTTPException(
                status_code=500,
                detail=f"Invalid QA data for report generation: {validation_error}",
            ) from validation_error
        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate QA report: {error}",
            ) from error

        if not pdf_binary:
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
        # Fallback for any unexpected error.
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while processing QA check: {error}",
        ) from error
