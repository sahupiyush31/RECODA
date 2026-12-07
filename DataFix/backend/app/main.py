import os
from urllib.parse import unquote
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from app.models.db import init_db
from app.api.endpoints import router as api_router

# Initialize database
init_db()

app = FastAPI(
    title="RECODA --- Autonomous Data Quality & Repair Engine",
    description="Inspects datasets, identifies data quality issues, safely repairs deterministic issues, and routes uncertain items to humans.",
    version="1.0.0"
)

BLOCKED_EXTENSIONS = (".env", ".sql", ".bak", ".log", ".pem", ".key", ".zip", ".db", ".sqlite", ".sqlite3")
BLOCKED_SEGMENTS = ("backup", "backups", ".git", ".env")


@app.middleware("http")
async def block_sensitive_paths_and_add_headers(request: Request, call_next):
    raw_path = unquote(request.url.path).lower()
    segments = [s for s in raw_path.split("/") if s]
    if any(seg.startswith(".") or seg in BLOCKED_SEGMENTS for seg in segments) or raw_path.endswith(BLOCKED_EXTENSIONS) or "api_key.txt" in raw_path:
        return JSONResponse(status_code=403, content={"detail": "Forbidden"})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# CORS configuration
allowed_origins_env = os.environ.get(
    "ALLOWED_ORIGINS",
    "https://recoda.onrender.com,http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5500,http://localhost:5500"
)
allowed_origins = [o.strip() for o in allowed_origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# API router
app.include_router(api_router, prefix="/api")

# Serve frontend static assets
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
def serve_index():
    index_file = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "RECODA Backend is running. Please open the frontend."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
