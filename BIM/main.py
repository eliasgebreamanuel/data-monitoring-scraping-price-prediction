import sys
from pathlib import Path

# Allow running this module as a script (python BIM/main.py)
# by adding the project root to sys.path when executed directly.
if __name__ == "__main__" and __package__ is None:
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root))

from fastapi import FastAPI
from BIM.qa.route import qa_router
from BIM.qa.pipeline_route import qa_pipeline_router
from BIM.qto.route import qto_router
from BIM.boq.route import boq_router
from BIM.reports.route import reports_router


app = FastAPI(title="BIM API", version="0.1.0")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


# import routes from qa
app.include_router(qa_router)
app.include_router(qa_pipeline_router)
app.include_router(qto_router)
app.include_router(boq_router)
app.include_router(reports_router)