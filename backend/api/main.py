"""
FastAPI Main Application.

This module creates the FastAPI application with:
- CORS support for Gradio frontend
- Router registration
- Error handling
- WebSocket support
- Static file serving
"""

import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.api.routes import interview


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Create FastAPI app
app = FastAPI(
    title="Interview Assessment API",
    description="REST API and WebSocket endpoints for AI-powered interview assessment",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)


# ============================================================================
# CORS Configuration
# ============================================================================

# Allow Gradio frontend to access API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:7860",  # Gradio default
        "http://127.0.0.1:7860",
        "http://localhost:3000",  # Development
        "http://localhost:8000",  # API server
        "*"  # Allow all for development (restrict in production)
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "details": str(exc),
            "path": str(request.url)
        }
    )


# ============================================================================
# Router Registration
# ============================================================================

# Include interview routes
app.include_router(interview.router)


# ============================================================================
# Static Files
# ============================================================================

# Serve data directory for downloads (in production, use CDN)
data_dir = Path("./data")
data_dir.mkdir(parents=True, exist_ok=True)

try:
    app.mount("/data", StaticFiles(directory=str(data_dir)), name="data")
except Exception as e:
    logger.warning(f"Could not mount /data directory: {e}")


# ============================================================================
# Root Endpoints
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Interview Assessment API",
        "version": "1.0.0",
        "docs": "/api/docs",
        "health": "/api/health",
        "endpoints": {
            "start_session": "POST /api/sessions/start",
            "record_answer": "POST /api/sessions/{session_id}/record",
            "analyze_answer": "POST /api/sessions/{session_id}/analyze",
            "get_question": "GET /api/sessions/{session_id}/question/{num}",
            "get_progress": "GET /api/sessions/{session_id}/progress",
            "pdf_report": "GET /api/sessions/{session_id}/report/pdf",
            "html_report": "GET /api/sessions/{session_id}/report/html",
            "audio_download": "GET /api/sessions/{session_id}/audio/all",
            "websocket": "WS /api/ws/{session_id}/transcribe"
        }
    }


@app.on_event("startup")
async def startup_event():
    """Execute on application startup."""
    logger.info("=" * 60)
    logger.info("Interview Assessment API Starting...")
    logger.info("=" * 60)
    logger.info("API Docs: http://localhost:8000/api/docs")
    logger.info("WebSocket: ws://localhost:8000/api/ws/{session_id}/transcribe")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Execute on application shutdown."""
    logger.info("Interview Assessment API Shutting Down...")


# ============================================================================
# Run Server (for development)
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
