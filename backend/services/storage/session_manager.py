"""
Session Manager for Interview System.

This module provides comprehensive session management for the humility assessment
interview system, including:
- Multi-session support with concurrent interviews
- Real-time score tracking and cumulative averages
- Transcript and audio file management
- Factor analysis aggregation across questions
- Session persistence in JSON format
- Auto-save functionality
"""

import os
import json
import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict, field
from collections import defaultdict
import uuid

from backend.models.schemas import (
    FactorName,
    FactorScore,
    AgentResponse,
    TranscriptSegment,
    InterviewQuestion,
    EvidenceSpan
)


logger = logging.getLogger(__name__)


@dataclass
class QuestionData:
    """Data for a single interview question."""
    question_num: int
    question: InterviewQuestion
    transcript: List[TranscriptSegment] = field(default_factory=list)
    audio_file: Optional[str] = None
    response_text: str = ""
    analysis_results: List[AgentResponse] = field(default_factory=list)
    factor_scores: Dict[str, FactorScore] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "question_num": self.question_num,
            "question": {
                "question_id": self.question.question_id,
                "question_text": self.question.question_text,
                "context": self.question.context,
                "factors_targeted": [f.value for f in self.question.factors_targeted]
            },
            "transcript": [
                {
                    "speaker": seg.speaker,
                    "text": seg.text,
                    "segment_id": seg.segment_id,
                    "timestamp": getattr(seg, 'timestamp', None),
                    "confidence": getattr(seg, 'confidence', None)
                }
                for seg in self.transcript
            ],
            "audio_file": self.audio_file,
            "response_text": self.response_text,
            "factor_scores": {
                factor: {
                    "factor_name": score.factor_name.value,
                    "score": score.score,
                    "confidence": score.confidence,
                    "justification": score.justification,
                    "agent_id": score.agent_id,
                    "evidence_spans": [
                        {
                            "text": span.text,
                            "start_idx": span.start_idx,
                            "end_idx": span.end_idx,
                            "speaker": getattr(span, 'speaker', None)
                        }
                        for span in score.evidence_spans
                    ] if score.evidence_spans else [],
                    "metadata": score.metadata
                }
                for factor, score in self.factor_scores.items()
            },
            "timestamp": self.timestamp
        }


@dataclass
class InterviewSession:
    """Complete interview session data."""
    session_id: str
    candidate_name: str
    start_time: str
    end_time: Optional[str] = None
    status: str = "active"  # active, paused, completed
    current_question_num: int = 0
    questions: List[QuestionData] = field(default_factory=list)
    cumulative_scores: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "session_id": self.session_id,
            "candidate_name": self.candidate_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.status,
            "current_question_num": self.current_question_num,
            "questions": [q.to_dict() for q in self.questions],
            "cumulative_scores": self.cumulative_scores,
            "metadata": self.metadata
        }


class SessionManager:
    """
    Manages interview sessions with real-time tracking and persistence.

    Features:
    - Create and manage multiple concurrent sessions
    - Real-time score tracking with cumulative averages
    - Transcript and audio file management
    - Factor analysis aggregation
    - Auto-save to JSON after updates
    - Session state persistence

    Attributes:
        sessions: Dictionary of active sessions by session_id
        storage_dir: Directory for session data storage
        auto_save: Whether to auto-save after updates
    """

    def __init__(
        self,
        storage_dir: Optional[str] = None,
        auto_save: bool = True
    ):
        """
        Initialize the session manager.

        Args:
            storage_dir: Directory for session storage (default: ./data/sessions)
            auto_save: Enable auto-save after each update
        """
        # Storage configuration
        if storage_dir:
            self.storage_dir = Path(storage_dir)
        else:
            self.storage_dir = Path("./data/sessions")

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.auto_save = auto_save

        # In-memory session storage
        self.sessions: Dict[str, InterviewSession] = {}

        # Lock for thread-safe operations
        self._lock = asyncio.Lock()

        logger.info(
            f"Initialized SessionManager: "
            f"storage_dir={self.storage_dir}, auto_save={auto_save}"
        )

    def _generate_session_id(self) -> str:
        """Generate unique session ID."""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    def _get_session_path(self, session_id: str) -> Path:
        """Get file path for session data."""
        return self.storage_dir / f"{session_id}.json"

    async def _save_session(self, session_id: str) -> None:
        """
        Save session to disk.

        Args:
            session_id: Session ID to save
        """
        if session_id not in self.sessions:
            logger.warning(f"Session not found for saving: {session_id}")
            return

        try:
            session_path = self._get_session_path(session_id)
            session_data = self.sessions[session_id].to_dict()

            # Write to temp file first, then rename (atomic operation)
            temp_path = session_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)

            temp_path.rename(session_path)
            logger.debug(f"Saved session: {session_id}")

        except Exception as e:
            logger.error(f"Failed to save session {session_id}: {e}", exc_info=True)

    async def load_session(self, session_id: str) -> Optional[InterviewSession]:
        """
        Load session from disk.

        Args:
            session_id: Session ID to load

        Returns:
            InterviewSession if found, None otherwise
        """
        try:
            session_path = self._get_session_path(session_id)

            if not session_path.exists():
                logger.warning(f"Session file not found: {session_id}")
                return None

            with open(session_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Reconstruct session from JSON
            session = InterviewSession(
                session_id=data["session_id"],
                candidate_name=data["candidate_name"],
                start_time=data["start_time"],
                end_time=data.get("end_time"),
                status=data.get("status", "active"),
                current_question_num=data.get("current_question_num", 0),
                cumulative_scores=data.get("cumulative_scores", {}),
                metadata=data.get("metadata", {})
            )

            # Reconstruct questions (simplified - you may need full reconstruction)
            for q_data in data.get("questions", []):
                question = QuestionData(
                    question_num=q_data["question_num"],
                    question=InterviewQuestion(
                        question_id=q_data["question"]["question_id"],
                        question_text=q_data["question"]["question_text"],
                        context=q_data["question"].get("context", ""),
                        factors_targeted=[
                            FactorName(f) for f in q_data["question"]["factors_targeted"]
                        ]
                    ),
                    audio_file=q_data.get("audio_file"),
                    response_text=q_data.get("response_text", ""),
                    timestamp=q_data.get("timestamp", "")
                )
                session.questions.append(question)

            self.sessions[session_id] = session
            logger.info(f"Loaded session: {session_id}")
            return session

        except Exception as e:
            logger.error(f"Failed to load session {session_id}: {e}", exc_info=True)
            return None

    async def create_session(
        self,
        candidate_name: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new interview session.

        Args:
            candidate_name: Name of the candidate
            metadata: Optional metadata (e.g., interviewer, position)

        Returns:
            session_id: Unique session identifier
        """
        async with self._lock:
            session_id = self._generate_session_id()

            session = InterviewSession(
                session_id=session_id,
                candidate_name=candidate_name,
                start_time=datetime.now().isoformat(),
                metadata=metadata or {}
            )

            self.sessions[session_id] = session

            if self.auto_save:
                await self._save_session(session_id)

            logger.info(f"Created session: {session_id} for {candidate_name}")
            return session_id

    async def add_question(
        self,
        session_id: str,
        question: InterviewQuestion,
        question_num: int
    ) -> None:
        """
        Add a question to the session.

        Args:
            session_id: Session ID
            question: Interview question
            question_num: Question number (0-indexed)
        """
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            session = self.sessions[session_id]

            question_data = QuestionData(
                question_num=question_num,
                question=question
            )

            session.questions.append(question_data)
            session.current_question_num = question_num

            if self.auto_save:
                await self._save_session(session_id)

            logger.debug(f"Added question {question_num} to session {session_id}")

    async def update_transcript(
        self,
        session_id: str,
        question_num: int,
        transcript: List[TranscriptSegment]
    ) -> None:
        """
        Update transcript for a specific question.

        Args:
            session_id: Session ID
            question_num: Question number
            transcript: List of transcript segments
        """
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            session = self.sessions[session_id]

            # Find the question
            question_data = None
            for q in session.questions:
                if q.question_num == question_num:
                    question_data = q
                    break

            if not question_data:
                raise ValueError(f"Question {question_num} not found in session")

            question_data.transcript = transcript

            # Extract response text (candidate segments only)
            response_parts = [
                seg.text for seg in transcript
                if seg.speaker.lower() == "candidate"
            ]
            question_data.response_text = " ".join(response_parts)

            if self.auto_save:
                await self._save_session(session_id)

            logger.debug(f"Updated transcript for Q{question_num} in session {session_id}")

    async def update_scores(
        self,
        session_id: str,
        question_num: int,
        agent_responses
    ) -> None:
        """
        Update factor scores from agent analysis.

        Args:
            session_id: Session ID
            question_num: Question number
            agent_responses: Either List[AgentResponse] or dict (aggregated scores)
        """
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            session = self.sessions[session_id]

            # Find the question
            question_data = None
            for q in session.questions:
                if q.question_num == question_num:
                    question_data = q
                    break

            if not question_data:
                raise ValueError(f"Question {question_num} not found in session")

            # Handle both dict (aggregated scores) and List[AgentResponse]
            if isinstance(agent_responses, dict):
                # Store aggregated results directly
                question_data.analysis_results = agent_responses

                # Also extract factor scores from aggregated dict if present
                factor_scores_dict = agent_responses.get('factor_scores', {})
                if factor_scores_dict:
                    # Store individual factor scores
                    for factor_name, factor_data in factor_scores_dict.items():
                        if isinstance(factor_data, dict) and 'score' in factor_data:
                            # Create a minimal FactorScore-like object
                            question_data.factor_scores[factor_name] = type('obj', (object,), {
                                'score': factor_data.get('score', 0),
                                'confidence': factor_data.get('confidence', 0),
                                'justification': factor_data.get('justification', 'No justification'),
                                'evidence_spans': [],
                                'agent_id': 'aggregated',
                                'metadata': factor_data.get('metadata', {}),
                                'factor_name': type('obj', (object,), {'value': factor_name})()
                            })()

                logger.info(f"Stored aggregated scores for Q{question_num}: {len(question_data.factor_scores)} factors")
            elif isinstance(agent_responses, list):
                # Store analysis results
                question_data.analysis_results = agent_responses

                # Extract and store factor scores
                for response in agent_responses:
                    # Handle both AgentResponse objects and error strings
                    if isinstance(response, str):
                        logger.warning(f"Agent response is error string: {response}")
                        continue

                    if hasattr(response, 'error') and response.error:
                        logger.warning(f"Agent response has error: {response.error}")
                        continue

                    if hasattr(response, 'factor_scores'):
                        for score in response.factor_scores:
                            question_data.factor_scores[score.factor_name.value] = score

            # Recalculate cumulative scores
            await self._calculate_cumulative_scores(session_id)

            if self.auto_save:
                await self._save_session(session_id)

            logger.info(
                f"Updated scores for Q{question_num} in session {session_id}: "
                f"{len(question_data.factor_scores)} factors"
            )

    async def update_audio_file(
        self,
        session_id: str,
        question_num: int,
        audio_file_path: str
    ) -> None:
        """
        Update audio file path for a question.

        Args:
            session_id: Session ID
            question_num: Question number
            audio_file_path: Path to audio file
        """
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            session = self.sessions[session_id]

            for q in session.questions:
                if q.question_num == question_num:
                    q.audio_file = audio_file_path
                    break

            if self.auto_save:
                await self._save_session(session_id)

    async def _calculate_cumulative_scores(self, session_id: str) -> None:
        """
        Calculate cumulative scores across all questions.

        This computes:
        - Average score per factor across all questions
        - Overall confidence level
        - Evidence count
        - Question count per factor

        Args:
            session_id: Session ID
        """
        if session_id not in self.sessions:
            return

        session = self.sessions[session_id]

        # Aggregate scores by factor
        factor_data: Dict[str, Dict[str, List[float]]] = defaultdict(
            lambda: {"scores": [], "confidences": [], "evidence_count": 0}
        )

        for question_data in session.questions:
            for factor_name, score in question_data.factor_scores.items():
                factor_data[factor_name]["scores"].append(score.score)
                factor_data[factor_name]["confidences"].append(score.confidence)
                factor_data[factor_name]["evidence_count"] += len(score.evidence_spans or [])

        # Calculate averages
        cumulative_scores = {}
        for factor_name, data in factor_data.items():
            if data["scores"]:
                cumulative_scores[factor_name] = {
                    "average_score": round(sum(data["scores"]) / len(data["scores"]), 2),
                    "average_confidence": round(
                        sum(data["confidences"]) / len(data["confidences"]), 2
                    ),
                    "question_count": len(data["scores"]),
                    "total_evidence": data["evidence_count"],
                    "min_score": round(min(data["scores"]), 2),
                    "max_score": round(max(data["scores"]), 2)
                }

        session.cumulative_scores = cumulative_scores

        logger.debug(f"Calculated cumulative scores for session {session_id}")

    async def calculate_cumulative_scores(
        self,
        session_id: str
    ) -> Dict[str, Dict[str, Any]]:
        """
        Get cumulative factor scores across all questions.

        Args:
            session_id: Session ID

        Returns:
            Dictionary of factor averages and statistics
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")

        await self._calculate_cumulative_scores(session_id)
        return self.sessions[session_id].cumulative_scores

    async def get_session_progress(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Get current session progress for live display.

        Args:
            session_id: Session ID

        Returns:
            Dictionary with:
            - current_question_num
            - total_questions
            - cumulative_scores
            - status
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")

        session = self.sessions[session_id]

        return {
            "session_id": session_id,
            "candidate_name": session.candidate_name,
            "current_question_num": session.current_question_num,
            "total_questions": len(session.questions),
            "cumulative_scores": session.cumulative_scores,
            "status": session.status,
            "start_time": session.start_time
        }

    async def export_session_data(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Export complete session data for report generation.

        Args:
            session_id: Session ID

        Returns:
            Complete session data dictionary
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")

        return self.sessions[session_id].to_dict()

    async def complete_session(self, session_id: str) -> None:
        """
        Mark session as completed.

        Args:
            session_id: Session ID
        """
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            session = self.sessions[session_id]
            session.status = "completed"
            session.end_time = datetime.now().isoformat()

            if self.auto_save:
                await self._save_session(session_id)

            logger.info(f"Completed session: {session_id}")

    async def pause_session(self, session_id: str) -> None:
        """Pause an active session."""
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            self.sessions[session_id].status = "paused"

            if self.auto_save:
                await self._save_session(session_id)

    async def resume_session(self, session_id: str) -> None:
        """Resume a paused session."""
        async with self._lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session not found: {session_id}")

            self.sessions[session_id].status = "active"

            if self.auto_save:
                await self._save_session(session_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        List all sessions with summary info.

        Returns:
            List of session summaries
        """
        return [
            {
                "session_id": s.session_id,
                "candidate_name": s.candidate_name,
                "start_time": s.start_time,
                "status": s.status,
                "questions_count": len(s.questions),
                "current_question": s.current_question_num
            }
            for s in self.sessions.values()
        ]

    async def delete_session(self, session_id: str) -> None:
        """
        Delete a session from memory and disk.

        Args:
            session_id: Session ID to delete
        """
        async with self._lock:
            if session_id in self.sessions:
                del self.sessions[session_id]

            session_path = self._get_session_path(session_id)
            if session_path.exists():
                session_path.unlink()

            logger.info(f"Deleted session: {session_id}")

    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        """
        Get session by ID.

        Args:
            session_id: Session ID

        Returns:
            InterviewSession if found, None otherwise
        """
        return self.sessions.get(session_id)

    async def get_latest_scores(
        self,
        session_id: str,
        question_num: int
    ) -> Dict[str, FactorScore]:
        """
        Get scores for a specific question.

        Args:
            session_id: Session ID
            question_num: Question number

        Returns:
            Dictionary of factor scores
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session not found: {session_id}")

        session = self.sessions[session_id]

        for q in session.questions:
            if q.question_num == question_num:
                return q.factor_scores

        return {}

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"SessionManager("
            f"active_sessions={len(self.sessions)}, "
            f"storage_dir={self.storage_dir}"
            f")"
        )
