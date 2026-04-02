from fastapi import FastAPI
from .qa.route import qa_router
from .qto.route import qto_router
from .boq.route import boq_router


app = FastAPI(title="BIM API", version="0.1.0")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


# import routes from qa
app.include_router(qa_router)
app.include_router(qto_router)
app.include_router(boq_router)