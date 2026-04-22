from fastapi import FastAPI
from Scraper.routes import scraper_router 

app = FastAPI(title="Scraper API", version="0.1.0")

@app.get("/health")
def health():
    """Health check endpoint for the Scraper microservice."""
    return {"status": "ok", "service": "scraper"}

app.include_router(scraper_router)