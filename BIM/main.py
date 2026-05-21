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
from BIM.reports.route import reports_router
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="BIM API", version="0.1.0")

# Allow cross-origin requests from the frontend (development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


# import routes from qa
app.include_router(qa_router)
app.include_router(qa_pipeline_router)
app.include_router(qto_router)
app.include_router(reports_router)
