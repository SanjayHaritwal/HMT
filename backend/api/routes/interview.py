"""
FastAPI routes for interview system with WebSocket support.

This module provides complete REST API endpoints and WebSocket connections for:
- Session management
- Audio recording and transcription
- Agent analysis with factor scoring
- Progress tracking
- Report generation (PDF/HTML)
- Audio downloads
- Real-time transcription via WebSocket
"""

import os
import logging
import tempfile
import zipfile
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime

from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
    File,
    WebSocket,
    WebSocketDisconnect,
    BackgroundTasks
)
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator import ReportGenerator
from backend.services.audio.tts_service import TTSService
from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
from backend.core.agents.factor_agents.mind_change import MindChangeAgent
from backend.models.schemas import (
    FactorName,
    InterviewQuestion,
    TranscriptSegment,
    AnalysisRequest
)


logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(prefix="/api", tags=["interview"])

# Initialize services (singleton pattern)
session_manager = SessionManager()
report_generator = ReportGenerator()
tts_service = TTSService() if os.getenv("ELEVEN_API_KEY") else None

# Initialize agents
agents = {
    'admit_mistake': AdmitMistakeAgent(),
    'mind_change': MindChangeAgent(),
}

# Sample questions (in production, load from database)
INTERVIEW_QUESTIONS = [
    InterviewQuestion(
        question_id="q1",
        question_text="1) Can you tell me about a time when you received constructive criticism? How did you handle it?",
        context="Behavioral interview - feedback acceptance",
        factors_targeted=[FactorName.FEEDBACK_ACCEPTANCE, FactorName.ADMIT_MISTAKE]
    ),
    InterviewQuestion(
        question_id="q2",
        question_text="2) Describe a situation where you had to work with a difficult team member. How did you handle it?",
        context="Behavioral interview - collaboration",
        factors_targeted=[FactorName.SUPPORT_GROWTH, FactorName.SHARE_CREDIT]
    ),
    InterviewQuestion(
        question_id="q3",
        question_text="3) Tell me about a time when you made a mistake at work. How did you address it?",
        context="Behavioral interview - mistake handling",
        factors_targeted=[FactorName.ADMIT_MISTAKE, FactorName.LEARNER_MINDSET]
    ),
    InterviewQuestion(
        question_id="q4",
        question_text="4) How do you handle situations where you need to learn something new?",
        context="Behavioral interview - learning",
        factors_targeted=[FactorName.LEARNER_MINDSET, FactorName.KNOW_IT_ALL]
    ),
    InterviewQuestion(
        question_id="q5",
        question_text="5) Can you share an example of when you had to adapt to a significant change at work?",
        context="Behavioral interview - adaptability",
        factors_targeted=[FactorName.MIND_CHANGE, FactorName.LEARNER_MINDSET]
    )
]


# ============================================================================
# Request/Response Models
# ============================================================================

class StartSessionRequest(BaseModel):
    """Request model for starting a new session."""
    candidate_name: str = Field(..., min_length=1, max_length=100)
    metadata: Optional[Dict[str, Any]] = None


class StartSessionResponse(BaseModel):
    """Response model for session start."""
    session_id: str
    first_question: Dict[str, Any]
    status: str = "started"


class TranscriptRequest(BaseModel):
    """Request model for submitting transcript."""
    transcript_text: str
    question_num: int


class AnalyzeResponse(BaseModel):
    """Response model for analysis results."""
    factor_scores: Dict[str, Dict[str, Any]]
    cumulative_scores: Dict[str, Dict[str, Any]]
    evidence: List[Dict[str, Any]]
    status: str = "analyzed"


class ProgressResponse(BaseModel):
    """Response model for session progress."""
    session_id: str
    candidate_name: str
    current_question_num: int
    total_questions: int
    cumulative_scores: Dict[str, Dict[str, Any]]
    status: str


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    details: Optional[str] = None


# ============================================================================
# Endpoint 1: POST /api/sessions/start
# ============================================================================

@router.post("/sessions/start", response_model=StartSessionResponse)
async def start_session(request: StartSessionRequest):
    """
    Start a new interview session.

    Creates a new session, initializes with first question, and returns
    session details.

    Args:
        request: StartSessionRequest with candidate_name

    Returns:
        StartSessionResponse with session_id and first question
    """
    try:
        logger.info(f"Starting session for: {request.candidate_name}")

        # Create session
        session_id = await session_manager.create_session(
            candidate_name=request.candidate_name,
            metadata=request.metadata or {}
        )

        # Add first question
        first_question = INTERVIEW_QUESTIONS[0]
        await session_manager.add_question(
            session_id,
            first_question,
            question_num=0
        )

        logger.info(f"Session created: {session_id}")

        return StartSessionResponse(
            session_id=session_id,
            first_question={
                "question_id": first_question.question_id,
                "question_text": first_question.question_text,
                "question_num": 0,
                "total_questions": len(INTERVIEW_QUESTIONS)
            }
        )

    except Exception as e:
        logger.error(f"Session start failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 2: POST /api/sessions/{session_id}/record
# ============================================================================

@router.post("/sessions/{session_id}/record")
async def record_answer(
    session_id: str,
    question_num: int,
    audio_file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Process recorded audio answer.

    Saves audio file and performs transcription (mock for now).

    Args:
        session_id: Session ID
        question_num: Question number (0-indexed)
        audio_file: Uploaded audio file
        background_tasks: FastAPI background tasks

    Returns:
        Dict with transcript_text
    """
    try:
        logger.info(f"Recording answer for session {session_id}, Q{question_num}")

        # Verify session exists
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Save audio file
        audio_dir = Path(f"./data/audio/{session_id}")
        audio_dir.mkdir(parents=True, exist_ok=True)

        audio_path = audio_dir / f"question_{question_num}.mp3"
        with open(audio_path, "wb") as f:
            content = await audio_file.read()
            f.write(content)

        # Update session with audio path
        await session_manager.update_audio_file(
            session_id,
            question_num,
            str(audio_path)
        )

        # TODO: Implement actual speech-to-text transcription
        # For now, return mock transcript
        transcript_text = (
            "This is a mock transcript of the candidate's response. "
            "In production, this would be generated from the audio file using "
            "a speech-to-text service like OpenAI Whisper or Google Speech-to-Text."
        )

        logger.info(f"Audio saved and transcribed for Q{question_num}")

        return {
            "transcript_text": transcript_text,
            "audio_path": str(audio_path),
            "status": "transcribed"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Recording failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 3: POST /api/sessions/{session_id}/analyze
# ============================================================================

@router.post("/sessions/{session_id}/analyze", response_model=AnalyzeResponse)
async def analyze_answer(
    session_id: str,
    request: TranscriptRequest
):
    """
    Analyze candidate's transcript with AI agents.

    Runs factor analysis using AdmitMistake and MindChange agents,
    calculates cumulative scores.

    Args:
        session_id: Session ID
        request: TranscriptRequest with transcript and question_num

    Returns:
        AnalyzeResponse with factor scores and evidence
    """
    try:
        logger.info(f"Analyzing answer for session {session_id}, Q{request.question_num}")

        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Get question data
        if request.question_num >= len(session.questions):
            raise HTTPException(status_code=400, detail="Invalid question number")

        question_data = session.questions[request.question_num]

        # Create transcript segments
        transcript = [
            TranscriptSegment(
                speaker="candidate",
                text=request.transcript_text,
                segment_id=f"seg_{request.question_num}_001"
            )
        ]

        # Update session transcript
        await session_manager.update_transcript(
            session_id,
            request.question_num,
            transcript
        )

        # Create analysis request
        analysis_request = AnalysisRequest(
            session_id=session_id,
            question=question_data.question,
            transcript=transcript,
            factors_to_analyze=question_data.question.factors_targeted
        )

        # Run agents
        agent_responses = []
        for agent_name, agent in agents.items():
            try:
                response = await agent.analyze(analysis_request)
                agent_responses.append(response)
                logger.info(f"Agent {agent_name} completed analysis")
            except Exception as e:
                logger.error(f"Agent {agent_name} failed: {e}")

        # Update scores in session
        if agent_responses:
            await session_manager.update_scores(
                session_id,
                request.question_num,
                agent_responses
            )

        # Get cumulative scores
        cumulative_scores = await session_manager.calculate_cumulative_scores(session_id)

        # Extract factor scores for this question
        question_scores = {}
        for response in agent_responses:
            for score in response.factor_scores:
                question_scores[score.factor_name.value] = {
                    "score": score.score,
                    "confidence": score.confidence,
                    "justification": score.justification,
                    "agent_id": score.agent_id
                }

        # Extract evidence
        evidence = []
        for response in agent_responses:
            for score in response.factor_scores:
                for span in (score.evidence_spans or []):
                    evidence.append({
                        "factor": score.factor_name.value,
                        "text": span.text,
                        "start_idx": span.start_idx,
                        "end_idx": span.end_idx
                    })

        logger.info(f"Analysis complete: {len(question_scores)} factors scored")

        return AnalyzeResponse(
            factor_scores=question_scores,
            cumulative_scores=cumulative_scores,
            evidence=evidence[:10]  # Limit to 10 evidence items
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 4: GET /api/sessions/{session_id}/question/{num}
# ============================================================================

@router.get("/sessions/{session_id}/question/{num}")
async def get_question(session_id: str, num: int):
    """
    Get question details with TTS audio.

    Args:
        session_id: Session ID
        num: Question number (0-indexed)

    Returns:
        Dict with question_text and question_audio_url
    """
    try:
        logger.info(f"Getting question {num} for session {session_id}")

        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Get question
        if num >= len(INTERVIEW_QUESTIONS):
            raise HTTPException(status_code=404, detail="Question not found")

        question = INTERVIEW_QUESTIONS[num]

        # Generate TTS audio if available
        audio_url = None
        if tts_service and tts_service.has_api_key:
            try:
                # Generate audio
                audio_bytes = await tts_service.speak_question(question.question_text)

                # Save to file
                audio_dir = Path(f"./data/tts/{session_id}")
                audio_dir.mkdir(parents=True, exist_ok=True)
                audio_path = audio_dir / f"question_{num}.mp3"

                await tts_service.save_audio(audio_bytes, str(audio_path))

                audio_url = f"/api/sessions/{session_id}/tts/{num}"
                logger.info(f"TTS audio generated for Q{num}")

            except Exception as e:
                logger.warning(f"TTS generation failed: {e}")

        # Add question to session if not already added
        if num >= len(session.questions):
            await session_manager.add_question(session_id, question, num)

        return {
            "question_id": question.question_id,
            "question_text": question.question_text,
            "question_num": num,
            "total_questions": len(INTERVIEW_QUESTIONS),
            "audio_url": audio_url,
            "factors_targeted": [f.value for f in question.factors_targeted]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get question failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 5: GET /api/sessions/{session_id}/progress
# ============================================================================

@router.get("/sessions/{session_id}/progress", response_model=ProgressResponse)
async def get_progress(session_id: str):
    """
    Get current session progress with cumulative scores.

    Args:
        session_id: Session ID

    Returns:
        ProgressResponse with current state and scores
    """
    try:
        logger.info(f"Getting progress for session {session_id}")

        progress = await session_manager.get_session_progress(session_id)

        return ProgressResponse(**progress)

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Get progress failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 6: GET /api/sessions/{session_id}/report/pdf
# ============================================================================

@router.get("/sessions/{session_id}/report/pdf")
async def generate_pdf_report(session_id: str):
    """
    Generate and download PDF report.

    Args:
        session_id: Session ID

    Returns:
        FileResponse with PDF file
    """
    try:
        logger.info(f"Generating PDF report for session {session_id}")

        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Export session data
        session_data = await session_manager.export_session_data(session_id)

        # Generate PDF
        output_dir = Path("./data/reports")
        output_dir.mkdir(parents=True, exist_ok=True)

        pdf_path = output_dir / f"{session_id}.pdf"
        report_generator.generate_report(session_data, str(pdf_path))

        logger.info(f"PDF generated: {pdf_path}")

        return FileResponse(
            path=str(pdf_path),
            filename=f"interview_report_{session.candidate_name}_{datetime.now().strftime('%Y%m%d')}.pdf",
            media_type="application/pdf"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"PDF generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 7: GET /api/sessions/{session_id}/report/html
# ============================================================================

@router.get("/sessions/{session_id}/report/html")
async def generate_html_report(session_id: str):
    """
    Generate and download HTML report.

    Args:
        session_id: Session ID

    Returns:
        FileResponse with HTML file
    """
    try:
        logger.info(f"Generating HTML report for session {session_id}")

        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Export session data
        session_data = await session_manager.export_session_data(session_id)

        # Generate HTML (simple template for now)
        html_content = _generate_html_report(session_data)

        # Save to file
        output_dir = Path("./data/reports")
        output_dir.mkdir(parents=True, exist_ok=True)

        html_path = output_dir / f"{session_id}.html"
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"HTML generated: {html_path}")

        return FileResponse(
            path=str(html_path),
            filename=f"interview_report_{session.candidate_name}_{datetime.now().strftime('%Y%m%d')}.html",
            media_type="text/html"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"HTML generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 8: GET /api/sessions/{session_id}/audio/all
# ============================================================================

@router.get("/sessions/{session_id}/audio/all")
async def download_all_audio(session_id: str):
    """
    Package all audio recordings in ZIP file.

    Args:
        session_id: Session ID

    Returns:
        FileResponse with ZIP file
    """
    try:
        logger.info(f"Creating audio ZIP for session {session_id}")

        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Create ZIP file
        output_dir = Path("./data/reports")
        output_dir.mkdir(parents=True, exist_ok=True)

        zip_path = output_dir / f"{session_id}_audio.zip"

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for q_data in session.questions:
                if q_data.audio_file and Path(q_data.audio_file).exists():
                    arcname = f"question_{q_data.question_num + 1}.mp3"
                    zipf.write(q_data.audio_file, arcname)
                    logger.debug(f"Added {arcname} to ZIP")

        if not zipf.namelist():
            raise HTTPException(status_code=404, detail="No audio files found")

        logger.info(f"Audio ZIP created: {zip_path}")

        return FileResponse(
            path=str(zip_path),
            filename=f"interview_audio_{session.candidate_name}_{datetime.now().strftime('%Y%m%d')}.zip",
            media_type="application/zip"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio ZIP creation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Endpoint 9: WebSocket /ws/{session_id}/transcribe
# ============================================================================

@router.websocket("/ws/{session_id}/transcribe")
async def websocket_transcribe(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time transcription.

    Accepts audio chunks and sends back partial transcripts.

    Args:
        websocket: WebSocket connection
        session_id: Session ID
    """
    await websocket.accept()
    logger.info(f"WebSocket connected for session {session_id}")

    try:
        # Verify session
        session = session_manager.get_session(session_id)
        if not session:
            await websocket.send_json({"error": "Session not found"})
            await websocket.close()
            return

        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "status": "ready"
        })

        # Listen for audio chunks
        while True:
            # Receive data
            data = await websocket.receive()

            if "bytes" in data:
                # Audio chunk received
                audio_chunk = data["bytes"]

                # TODO: Implement real-time transcription
                # For now, send mock partial transcript
                partial_transcript = "Partial transcript from audio chunk..."

                await websocket.send_json({
                    "type": "partial_transcript",
                    "text": partial_transcript,
                    "is_final": False
                })

            elif "text" in data:
                # Text message received (e.g., control commands)
                message = data["text"]
                logger.debug(f"WebSocket message: {message}")

                if message == "finalize":
                    # Send final transcript
                    await websocket.send_json({
                        "type": "final_transcript",
                        "text": "Final complete transcript...",
                        "is_final": True
                    })

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        await websocket.send_json({"error": str(e)})
        await websocket.close()


# ============================================================================
# Helper: TTS Audio Download
# ============================================================================

@router.get("/sessions/{session_id}/tts/{question_num}")
async def download_tts_audio(session_id: str, question_num: int):
    """
    Download TTS audio for a question.

    Args:
        session_id: Session ID
        question_num: Question number

    Returns:
        FileResponse with audio file
    """
    try:
        audio_path = Path(f"./data/tts/{session_id}/question_{question_num}.mp3")

        if not audio_path.exists():
            raise HTTPException(status_code=404, detail="Audio file not found")

        return FileResponse(
            path=str(audio_path),
            media_type="audio/mpeg",
            filename=f"question_{question_num + 1}.mp3"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS download failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Helper Functions
# ============================================================================

def _generate_html_report(session_data: Dict[str, Any]) -> str:
    """
    Generate HTML report from session data.

    Args:
        session_data: Session data dictionary

    Returns:
        HTML string
    """
    candidate_name = session_data.get("candidate_name", "Unknown")
    cumulative_scores = session_data.get("cumulative_scores", {})

    # Calculate overall humility score
    humility_scores = []
    for factor in ['admit_mistake', 'mind_change', 'learner_mindset', 'brag_flag',
                   'blame_shift', 'know_it_all', 'feedback_acceptance', 'support_growth']:
        if factor in cumulative_scores:
            humility_scores.append(cumulative_scores[factor].get('average_score', 0))

    humility_avg = sum(humility_scores) / len(humility_scores) if humility_scores else 0.0

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Interview Report - {candidate_name}</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 40px;
                background-color: #1A1A1A;
                color: #E0E0E0;
            }}
            .header {{
                border-left: 4px solid #2E86AB;
                padding-left: 20px;
                margin-bottom: 30px;
            }}
            h1 {{ color: #2E86AB; }}
            .score-card {{
                background-color: #2A2A2A;
                border-radius: 8px;
                padding: 20px;
                margin: 20px 0;
            }}
            .score-value {{
                font-size: 36px;
                font-weight: bold;
                color: #EF5350;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
            }}
            th {{
                background-color: #2E86AB;
                color: white;
                padding: 12px;
                text-align: left;
            }}
            td {{
                background-color: #2A2A2A;
                padding: 10px;
                border-bottom: 1px solid #3A3A3A;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Comprehensive Interview Analysis</h1>
            <p>{candidate_name} " Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="score-card">
            <h2>Humility</h2>
            <div class="score-value">{humility_avg:.1f}/10</div>
            <p>Average of all humility factors</p>
        </div>

        <h2>Factor Scores</h2>
        <table>
            <thead>
                <tr>
                    <th>Factor</th>
                    <th>Score</th>
                    <th>Confidence</th>
                </tr>
            </thead>
            <tbody>
    """

    for factor, data in sorted(cumulative_scores.items()):
        html += f"""
                <tr>
                    <td>{factor.replace('_', ' ').title()}</td>
                    <td>{data.get('average_score', 0):.2f}</td>
                    <td>{data.get('average_confidence', 0):.2f}</td>
                </tr>
        """

    html += """
            </tbody>
        </table>
    </body>
    </html>
    """

    return html


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
async def health_check():
    """API health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "session_manager": "active",
            "report_generator": "active",
            "tts_service": "active" if tts_service and tts_service.has_api_key else "disabled",
            "agents": list(agents.keys())
        }
    }
