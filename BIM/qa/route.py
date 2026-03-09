from fastapi import APIRouter, Request, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from .task_handler import TaskHandler

qa_router = APIRouter(prefix="/bim/qa", tags=["QA"])

@qa_router.post("/")
async def qa_root(request: Request):
    """
    Placeholder POST endpoint for /bim/qa.
    Expects JSON payload and returns confirmation.
    """
    data = await request.json()
    return JSONResponse({"message": "Received QA POST request.", "payload": data})


@qa_router.post("/check")
async def check(file: UploadFile = File(...)):
    """
    Accepts a binary file, validates it is not empty, and returns appropriate
    error messages for invalid requests.
    """
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=400,
            detail="File must not be empty.",
        )
    task_handler = TaskHandler()
    result = task_handler.run_and_print()
    return JSONResponse({
        "message": "Check complete.",
        "filename": file.filename or "unknown",
        "size": len(contents),
        "result": result,
    })
