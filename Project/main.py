import uvicorn
from fastapi import FastAPI
from routes.endpoints import router as project_router

app = FastAPI(title="Project Microservice")
@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}
app.include_router(project_router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)