from fastapi import FastAPI

from .routes import coohom_router

app = FastAPI(title="Coohom API", version="0.1.0")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


app.include_router(coohom_router)
