"""
FastAPI Application for AHP Humility Interview Assistant.

This module provides the complete FastAPI application with:
- WebSocket support for real-time transcription
- CORS configuration for Gradio frontend
- Service initialization and management
- Background tasks for cleanup
- Global exception handling
- Static file serving
- Health check endpoints
"""

import os
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError


# Import services
from backend.services.audio.tts_service import TTSService
from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator import ReportGenerator
from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
from backend.core.agents.factor_agents.mind_change import MindChangeAgent

# Import routes
from backend.api.routes import interview


# ============================================================================
# Logging Configuration
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="AHP Humility Interview Assistant",
    description="AI-powered interview analysis system for humility assessment with real-time transcription",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)


# ============================================================================
# CORS Configuration
# ============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:7860",      # Gradio default
        "http://127.0.0.1:7860",
        "http://localhost:3000",      # Alternative frontend
        "http://127.0.0.1:3000",
        "http://localhost:8000",      # API server
        "http://127.0.0.1:8000",
        "*"  # Allow all for development (restrict in production)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Global Service Instances
# ============================================================================

# Services initialized on startup
stt_service: Optional[object] = None  # STT service (to be implemented)
tts_service: Optional[TTSService] = None
session_manager: Optional[SessionManager] = None
report_generator: Optional[ReportGenerator] = None
agents: Dict[str, object] = {}


# ============================================================================
# WebSocket Connection Manager
# ============================================================================

class ConnectionManager:
    """
    Manage WebSocket connections for multiple clients.

    Features:
    - Multiple clients per session
    - Broadcast messages to all clients in a session
    - Connection lifecycle management
    """

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, session_id: str):
        """
        Accept and register a new WebSocket connection.

        Args:
            websocket: WebSocket connection
            session_id: Session ID for grouping connections
        """
        await websocket.accept()

        async with self._lock:
            if session_id not in self.active_connections:
                self.active_connections[session_id] = []
            self.active_connections[session_id].append(websocket)

        logger.info(f"WebSocket connected: session={session_id}, total={len(self.active_connections[session_id])}")

    def disconnect(self, websocket: WebSocket, session_id: str):
        """
        Remove a WebSocket connection.

        Args:
            websocket: WebSocket to disconnect
            session_id: Session ID
        """
        if session_id in self.active_connections:
            try:
                self.active_connections[session_id].remove(websocket)
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
                logger.info(f"WebSocket disconnected: session={session_id}")
            except ValueError:
                pass

    async def send_message(self, session_id: str, message: dict):
        """
        Send message to all clients in a session.

        Args:
            session_id: Session ID
            message: Message dictionary to send
        """
        if session_id not in self.active_connections:
            return

        disconnected = []

        for connection in self.active_connections[session_id]:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                disconnected.append(connection)

        # Clean up failed connections
        for connection in disconnected:
            self.disconnect(connection, session_id)

    async def broadcast(self, message: dict):
        """
        Broadcast message to all connected clients.

        Args:
            message: Message to broadcast
        """
        for session_id in list(self.active_connections.keys()):
            await self.send_message(session_id, message)

    def get_connection_count(self, session_id: str) -> int:
        """Get number of active connections for a session."""
        return len(self.active_connections.get(session_id, []))

    def get_total_connections(self) -> int:
        """Get total number of active connections."""
        return sum(len(conns) for conns in self.active_connections.values())


# Initialize connection manager
ws_manager = ConnectionManager()


# ============================================================================
# Startup Event
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize all services on application startup."""
    global stt_service, tts_service, session_manager, report_generator, agents

    logger.info("=" * 60)
    logger.info("Starting AHP Humility Interview Assistant...")
    logger.info("=" * 60)

    # Create necessary directories
    directories = [
        "data/sessions",
        "data/recordings",
        "data/reports",
        "data/audio",
        "data/tts",
        "data/cache",
        "frontend/static"
    ]

    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"Created directory: {directory}")

    # Initialize TTS service
    try:
        tts_service = TTSService()
        logger.info(f" TTS Service initialized: {tts_service}")
    except Exception as e:
        logger.warning(f"  TTS Service initialization failed: {e}")
        tts_service = None

    # Initialize Session Manager
    try:
        session_manager = SessionManager(storage_dir="./data/sessions", auto_save=True)
        logger.info(f" Session Manager initialized: {session_manager}")
    except Exception as e:
        logger.error(f"L Session Manager initialization failed: {e}")
        raise

    # Initialize Report Generator
    try:
        report_generator = ReportGenerator()
        logger.info(f" Report Generator initialized: {report_generator}")
    except Exception as e:
        logger.error(f"L Report Generator initialization failed: {e}")
        raise

    # Initialize Agents
    try:
        agents['admit_mistake'] = AdmitMistakeAgent(
            config={
                'llm_weight': 0.6,
                'rule_weight': 0.4,
                'model': 'openai/gpt-4o-mini',
                'temperature': 0.3
            }
        )
        agents['mind_change'] = MindChangeAgent(
            config={
                'llm_weight': 0.5,
                'rule_weight': 0.3,
                'evolution_weight': 0.2,
                'model': 'openai/gpt-4o-mini',
                'temperature': 0.3
            }
        )
        logger.info(f" Agents initialized: {list(agents.keys())}")
    except Exception as e:
        logger.error(f"L Agent initialization failed: {e}")
        raise

    # Store services in app.state for access by routes
    app.state.stt_service = stt_service
    app.state.tts_service = tts_service
    app.state.session_manager = session_manager
    app.state.report_generator = report_generator
    app.state.agents = agents
    app.state.ws_manager = ws_manager

    # Start background cleanup task
    asyncio.create_task(cleanup_old_sessions())
    logger.info(" Background cleanup task started")

    logger.info("=" * 60)
    logger.info("All services initialized successfully!")
    logger.info(f"API Docs: http://localhost:8000/api/docs")
    logger.info(f"Health Check: http://localhost:8000/health")
    logger.info(f"WebSocket: ws://localhost:8000/ws/{{session_id}}/transcribe")
    logger.info("=" * 60)


# ============================================================================
# Shutdown Event
# ============================================================================

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("=" * 60)
    logger.info("Shutting down AHP Interview Assistant...")
    logger.info("=" * 60)

    # Close all WebSocket connections
    total_connections = ws_manager.get_total_connections()
    if total_connections > 0:
        logger.info(f"Closing {total_connections} WebSocket connections...")
        await ws_manager.broadcast({
            "type": "shutdown",
            "message": "Server shutting down"
        })

    # Additional cleanup logic can be added here
    logger.info("Shutdown complete")


# ============================================================================
# Static File Serving
# ============================================================================

try:
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
except Exception as e:
    logger.warning(f"Could not mount /static: {e}")

try:
    app.mount("/recordings", StaticFiles(directory="data/recordings"), name="recordings")
except Exception as e:
    logger.warning(f"Could not mount /recordings: {e}")

try:
    app.mount("/reports", StaticFiles(directory="data/reports"), name="reports")
except Exception as e:
    logger.warning(f"Could not mount /reports: {e}")


# ============================================================================
# Router Registration
# ============================================================================

app.include_router(interview.router, tags=["interview"])


# ============================================================================
# Health Check Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint.

    Returns status of all services and system metrics.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "services": {
            "stt_service": stt_service is not None,
            "tts_service": tts_service is not None and tts_service.has_api_key,
            "session_manager": session_manager is not None,
            "report_generator": report_generator is not None,
            "agents": list(agents.keys()) if agents else []
        },
        "websocket": {
            "total_connections": ws_manager.get_total_connections(),
            "active_sessions": len(ws_manager.active_connections)
        },
        "system": {
            "data_dir_exists": Path("data").exists(),
            "sessions_count": len(session_manager.sessions) if session_manager else 0
        }
    }


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "AHP Humility Interview Assistant",
        "version": "1.0.0",
        "description": "AI-powered interview analysis system",
        "endpoints": {
            "health": "/health",
            "api_docs": "/api/docs",
            "redoc": "/api/redoc",
            "websocket": "/ws/{session_id}/transcribe"
        },
        "status": "online",
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# WebSocket Endpoint
# ============================================================================

@app.websocket("/ws/{session_id}/transcribe")
async def websocket_transcribe(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time transcription.

    Handles:
    - Live audio streaming
    - Partial transcript updates
    - Final transcript delivery
    - Multiple concurrent clients

    Args:
        websocket: WebSocket connection
        session_id: Session ID for grouping connections
    """
    await ws_manager.connect(websocket, session_id)

    try:
        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "status": "ready",
            "timestamp": datetime.now().isoformat()
        })

        # Main message loop
        while True:
            # Receive data (audio bytes or text commands)
            data = await websocket.receive()

            if "bytes" in data:
                # Audio chunk received
                audio_chunk = data["bytes"]

                # TODO: Implement real-time STT
                # For now, send mock partial transcript
                partial_text = "Partial transcript from audio chunk..."

                await ws_manager.send_message(session_id, {
                    "type": "partial_transcript",
                    "text": partial_text,
                    "is_final": False,
                    "timestamp": datetime.now().isoformat()
                })

                # Update session with partial transcript
                if session_manager:
                    try:
                        session = session_manager.get_session(session_id)
                        if session:
                            # Store partial transcript in session metadata
                            if 'partial_transcripts' not in session.metadata:
                                session.metadata['partial_transcripts'] = []
                            session.metadata['partial_transcripts'].append({
                                'text': partial_text,
                                'timestamp': datetime.now().isoformat()
                            })
                    except Exception as e:
                        logger.error(f"Failed to update partial transcript: {e}")

            elif "text" in data:
                # Text message/command received
                message = data["text"]
                logger.debug(f"WebSocket text message: {message}")

                if message == "finalize":
                    # Send final transcript
                    final_text = "Final complete transcript of the candidate's response."

                    await ws_manager.send_message(session_id, {
                        "type": "final_transcript",
                        "text": final_text,
                        "is_final": True,
                        "timestamp": datetime.now().isoformat()
                    })

                elif message == "ping":
                    # Heartbeat response
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, session_id)
        logger.info(f"WebSocket disconnected: session={session_id}")

    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e),
                "timestamp": datetime.now().isoformat()
            })
        except:
            pass
        finally:
            ws_manager.disconnect(websocket, session_id)


# ============================================================================
# Background Tasks
# ============================================================================

async def cleanup_old_sessions():
    """
    Background task to clean up old sessions.

    Runs every hour and removes sessions older than 24 hours.
    """
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour

            if session_manager:
                cutoff_time = datetime.now() - timedelta(hours=24)
                logger.info(f"Running session cleanup (cutoff: {cutoff_time})")

                # Get all sessions
                sessions = session_manager.list_sessions()
                cleaned_count = 0

                for session_info in sessions:
                    session_id = session_info['session_id']
                    start_time_str = session_info['start_time']

                    try:
                        start_time = datetime.fromisoformat(start_time_str)

                        # Delete if older than 24 hours and completed
                        if start_time < cutoff_time and session_info['status'] == 'completed':
                            await session_manager.delete_session(session_id)
                            cleaned_count += 1
                            logger.debug(f"Deleted old session: {session_id}")

                    except Exception as e:
                        logger.error(f"Failed to cleanup session {session_id}: {e}")

                if cleaned_count > 0:
                    logger.info(f"Cleaned up {cleaned_count} old sessions")

        except Exception as e:
            logger.error(f"Cleanup task error: {e}", exc_info=True)


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with structured response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "path": str(request.url),
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with detailed information."""
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation error",
            "details": exc.errors(),
            "path": str(request.url),
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "path": str(request.url),
            "timestamp": datetime.now().isoformat()
        }
    )


# ============================================================================
# Service Getter Functions (for dependency injection in routes)
# ============================================================================

def get_stt_service():
    """Get STT service instance."""
    if not stt_service:
        raise HTTPException(status_code=503, detail="STT service not initialized")
    return stt_service


def get_tts_service():
    """Get TTS service instance."""
    if not tts_service:
        raise HTTPException(status_code=503, detail="TTS service not initialized")
    return tts_service


def get_session_manager():
    """Get session manager instance."""
    if not session_manager:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    return session_manager


def get_report_generator():
    """Get report generator instance."""
    if not report_generator:
        raise HTTPException(status_code=503, detail="Report generator not initialized")
    return report_generator


def get_agents():
    """Get agents dictionary."""
    if not agents:
        raise HTTPException(status_code=503, detail="Agents not initialized")
    return agents


# ============================================================================
# Request Logging Middleware
# ============================================================================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    Log all HTTP requests and responses.

    Logs:
    - Request method and path
    - Response status code
    - Response time
    """
    start_time = datetime.now()

    # Process request
    response = await call_next(request)

    # Calculate duration
    duration = (datetime.now() - start_time).total_seconds()

    # Log request
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Duration: {duration:.3f}s"
    )

    return response


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    # Get configuration from environment
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    reload = os.getenv("APP_ENV", "development") == "development"

    logger.info(f"Starting server on {host}:{port} (reload={reload})")

    uvicorn.run(
        "backend.api.app:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )
