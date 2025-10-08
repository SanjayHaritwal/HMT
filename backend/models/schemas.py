"""
Pydantic models for AHP Humility Assessment System.

This module defines all data structures used throughout the application,
including factor scoring, evidence tracking, and analysis workflows.
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic import ConfigDict


class FactorName(str, Enum):
    """Enumeration of all 10 humility factors assessed in the system."""

    ADMIT_MISTAKE = "admit_mistake"
    MIND_CHANGE = "mind_change"
    SHARE_CREDIT = "share_credit"
    LEARNER_MINDSET = "learner_mindset"
    BRAG_FLAG = "brag_flag"
    BLAME_SHIFT = "blame_shift"
    KNOW_IT_ALL = "know_it_all"
    FEEDBACK_ACCEPTANCE = "feedback_acceptance"
    SUPPORT_GROWTH = "support_growth"
    PRAISE_HANDLING = "praise_handling"


class EvidenceSpan(BaseModel):
    """
    A span of text from the transcript that serves as evidence for a score.

    Attributes:
        text: The actual text excerpt from the transcript
        start_idx: Character index where the span starts in the full transcript
        end_idx: Character index where the span ends in the full transcript
    """

    text: str = Field(..., min_length=1, description="Evidence text from transcript")
    start_idx: int = Field(..., ge=0, description="Start character index")
    end_idx: int = Field(..., ge=0, description="End character index")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "text": "I made a mistake in the design phase",
            "start_idx": 125,
            "end_idx": 162
        }
    })

    @field_validator('end_idx')
    @classmethod
    def validate_indices(cls, v: int, info) -> int:
        """Ensure end_idx is greater than start_idx."""
        if 'start_idx' in info.data and v <= info.data['start_idx']:
            raise ValueError('end_idx must be greater than start_idx')
        return v

    @field_validator('text')
    @classmethod
    def validate_text_not_empty(cls, v: str) -> str:
        """Ensure text is not just whitespace."""
        if not v.strip():
            raise ValueError('Evidence text cannot be empty or whitespace only')
        return v.strip()


class FactorScore(BaseModel):
    """
    Score for a single humility factor with full explainability.

    Attributes:
        factor_name: The humility factor being scored
        score: Numerical score from 0 (low humility) to 10 (high humility)
        confidence: Agent's confidence in the score (0.0 to 1.0)
        justification: Explanation of the score (max 500 chars)
        evidence_spans: Text excerpts supporting the score
        agent_id: Identifier of the agent that produced this score
        metadata: Optional additional information from the agent
    """

    factor_name: FactorName = Field(..., description="Humility factor being assessed")
    score: float = Field(..., ge=0.0, le=10.0, description="Score from 0-10")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence level 0-1")
    justification: str = Field(..., max_length=500, min_length=10,
                               description="Explanation of score (max 500 chars)")
    evidence_spans: List[EvidenceSpan] = Field(
        default_factory=list,
        description="Supporting evidence from transcript",
        min_length=0,
        max_length=10
    )
    agent_id: str = Field(..., description="ID of agent that produced this score")
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional agent-specific information"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "factor_name": "admit_mistake",
            "score": 8.5,
            "confidence": 0.92,
            "justification": "Candidate clearly acknowledged design error and took ownership without deflection.",
            "evidence_spans": [
                {
                    "text": "I made a mistake in the design phase",
                    "start_idx": 125,
                    "end_idx": 162
                }
            ],
            "agent_id": "llm_agent_admit_mistake",
            "metadata": {"model": "gpt-5-mini", "tokens_used": 450}
        }
    })

    @field_validator('justification')
    @classmethod
    def validate_justification_content(cls, v: str) -> str:
        """Ensure justification is meaningful."""
        if not v.strip():
            raise ValueError('Justification cannot be empty')
        if len(v.strip()) < 10:
            raise ValueError('Justification must be at least 10 characters')
        return v.strip()


class AgentResponse(BaseModel):
    """
    Complete response from a single agent, including metadata and scores.

    Attributes:
        agent_id: Unique identifier for the agent
        agent_type: Type of agent (llm, rule_based, validator)
        factor_scores: List of factor scores produced by this agent
        execution_time_ms: Time taken to execute in milliseconds
        timestamp: When the analysis was performed
        error: Optional error message if agent failed
    """

    agent_id: str = Field(..., description="Unique agent identifier")
    agent_type: str = Field(..., description="Type of agent (llm/rule_based/validator)")
    factor_scores: List[FactorScore] = Field(
        default_factory=list,
        description="Scores produced by this agent"
    )
    execution_time_ms: float = Field(..., ge=0, description="Execution time in ms")
    timestamp: datetime = Field(default_factory=datetime.utcnow,
                                description="Analysis timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "agent_id": "llm_agent_admit_mistake",
            "agent_type": "llm",
            "factor_scores": [],
            "execution_time_ms": 1250.5,
            "timestamp": "2025-10-02T10:30:00Z",
            "error": None
        }
    })

    @field_validator('agent_type')
    @classmethod
    def validate_agent_type(cls, v: str) -> str:
        """Ensure agent_type is one of the valid types."""
        valid_types = {'llm', 'rule_based', 'validator', 'ensemble'}
        if v not in valid_types:
            raise ValueError(f'agent_type must be one of {valid_types}')
        return v


class InterviewQuestion(BaseModel):
    """
    Represents an interview question with context.

    Attributes:
        question_id: Unique identifier for the question
        question_text: The actual question asked
        context: Optional context about when/why this was asked
        factors_targeted: Which humility factors this question targets
    """

    question_id: str = Field(..., description="Unique question identifier")
    question_text: str = Field(..., min_length=10, description="The interview question")
    context: Optional[str] = Field(default=None, description="Additional context")
    factors_targeted: List[FactorName] = Field(
        default_factory=list,
        description="Factors this question is designed to assess"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "question_id": "q1_admit_mistake",
            "question_text": "Tell me about a time when you made a significant mistake at work.",
            "context": "Behavioral question targeting error acknowledgment",
            "factors_targeted": ["admit_mistake", "learner_mindset"]
        }
    })


class TranscriptSegment(BaseModel):
    """
    A single segment of interview transcript.

    Attributes:
        speaker: Who is speaking (interviewer, candidate, system)
        text: What was said
        timestamp_ms: Optional timestamp in milliseconds from start
        segment_id: Optional unique identifier for this segment
    """

    speaker: str = Field(..., description="Speaker identifier (interviewer/candidate/system)")
    text: str = Field(..., min_length=1, description="Spoken text")
    timestamp_ms: Optional[int] = Field(default=None, ge=0,
                                        description="Time from interview start in ms")
    segment_id: Optional[str] = Field(default=None, description="Unique segment identifier")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "speaker": "candidate",
            "text": "I made a mistake in the design phase that cost us two weeks.",
            "timestamp_ms": 125000,
            "segment_id": "seg_001"
        }
    })

    @field_validator('speaker')
    @classmethod
    def validate_speaker(cls, v: str) -> str:
        """Ensure speaker is normalized."""
        v = v.strip().lower()
        valid_speakers = {'interviewer', 'candidate', 'system', 'ai', 'human'}
        if v not in valid_speakers:
            # Allow any speaker but normalize
            pass
        return v

    @field_validator('text')
    @classmethod
    def validate_text_content(cls, v: str) -> str:
        """Ensure text is not empty."""
        if not v.strip():
            raise ValueError('Transcript text cannot be empty')
        return v.strip()


class AnalysisRequest(BaseModel):
    """
    Request to analyze an interview transcript.

    Attributes:
        session_id: Unique identifier for this interview session
        question: The interview question being analyzed
        transcript: List of transcript segments for this question
        factors_to_analyze: Which factors to score (if empty, analyze all)
        metadata: Optional additional request metadata
    """

    session_id: str = Field(..., description="Unique session identifier")
    question: InterviewQuestion = Field(..., description="The interview question")
    transcript: List[TranscriptSegment] = Field(
        ...,
        min_length=1,
        description="Transcript segments to analyze"
    )
    factors_to_analyze: List[FactorName] = Field(
        default_factory=list,
        description="Specific factors to analyze (empty = all)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional request metadata"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "session_id": "session_12345",
            "question": {
                "question_id": "q1",
                "question_text": "Tell me about a mistake you made.",
                "factors_targeted": ["admit_mistake"]
            },
            "transcript": [
                {
                    "speaker": "interviewer",
                    "text": "Tell me about a mistake you made."
                },
                {
                    "speaker": "candidate",
                    "text": "I made a design error that delayed the project."
                }
            ],
            "factors_to_analyze": ["admit_mistake", "mind_change"]
        }
    })

    @field_validator('transcript')
    @classmethod
    def validate_transcript_not_empty(cls, v: List[TranscriptSegment]) -> List[TranscriptSegment]:
        """Ensure transcript has at least one segment."""
        if not v:
            raise ValueError('Transcript must contain at least one segment')
        return v


class AnalysisResult(BaseModel):
    """
    Final aggregated analysis result for a transcript.

    Attributes:
        session_id: The interview session identifier
        question_id: The question that was analyzed
        factor_scores: Aggregated scores for each factor
        agent_responses: Raw responses from all agents
        overall_humility_score: Optional overall humility score (0-10)
        processing_time_ms: Total processing time in milliseconds
        timestamp: When the analysis was completed
        metadata: Optional additional result metadata
    """

    session_id: str = Field(..., description="Session identifier")
    question_id: str = Field(..., description="Question identifier")
    factor_scores: List[FactorScore] = Field(
        default_factory=list,
        description="Final aggregated factor scores"
    )
    agent_responses: List[AgentResponse] = Field(
        default_factory=list,
        description="Raw responses from all agents"
    )
    overall_humility_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=10.0,
        description="Overall humility score"
    )
    processing_time_ms: float = Field(..., ge=0, description="Total processing time in ms")
    timestamp: datetime = Field(default_factory=datetime.utcnow,
                                description="Completion timestamp")
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional result metadata"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "session_id": "session_12345",
            "question_id": "q1",
            "factor_scores": [],
            "agent_responses": [],
            "overall_humility_score": 7.5,
            "processing_time_ms": 2500.0,
            "timestamp": "2025-10-02T10:30:00Z",
            "metadata": {"version": "1.0.0"}
        }
    })


class SessionState(BaseModel):
    """
    State of an interview session.

    Attributes:
        session_id: Unique session identifier
        created_at: When the session was created
        updated_at: Last update timestamp
        status: Current status (active, completed, failed)
        questions_analyzed: List of question IDs analyzed in this session
        results: Analysis results for each question
    """

    session_id: str = Field(..., description="Unique session identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow,
                                 description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow,
                                 description="Last update timestamp")
    status: str = Field(default="active", description="Session status")
    questions_analyzed: List[str] = Field(
        default_factory=list,
        description="Question IDs analyzed"
    )
    results: Dict[str, AnalysisResult] = Field(
        default_factory=dict,
        description="Results keyed by question_id"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "session_id": "session_12345",
            "created_at": "2025-10-02T10:00:00Z",
            "updated_at": "2025-10-02T10:30:00Z",
            "status": "active",
            "questions_analyzed": ["q1", "q2"],
            "results": {}
        }
    })

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Ensure status is valid."""
        valid_statuses = {'active', 'completed', 'failed', 'pending'}
        if v not in valid_statuses:
            raise ValueError(f'status must be one of {valid_statuses}')
        return v
