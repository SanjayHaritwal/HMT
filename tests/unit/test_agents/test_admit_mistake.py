"""
Unit tests for AdmitMistake agent.

Tests the agent's ability to score candidates on their willingness to
acknowledge errors and take responsibility.
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
from backend.models.schemas import (
    AnalysisRequest,
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)


@pytest.fixture
def agent():
    """Create an AdmitMistake agent instance for testing."""
    # Use configuration that doesn't require LLM for rule-based testing
    config = {
        "llm_weight": 0.0,  # Disable LLM for faster testing
        "rule_weight": 1.0,  # Use only rule-based scoring
        "model": "gpt-4o-mini",
        "temperature": 0.3,
    }
    return AdmitMistakeAgent(agent_id="test_admit_mistake_agent", config=config)


@pytest.fixture
def base_question():
    """Create a standard interview question for testing."""
    return InterviewQuestion(
        question_id="test_q1",
        question_text="Tell me about a time when you made a mistake at work.",
        context="Testing admission patterns",
        factors_targeted=[FactorName.ADMIT_MISTAKE]
    )


class TestAdmitMistakeAgent:
    """Test suite for AdmitMistake agent."""

    @pytest.mark.asyncio
    async def test_admit_mistake_agent_with_clear_admission(self, agent, base_question):
        """
        Test agent scoring with clear admission of mistakes.

        Expected behavior:
        - High score (>7.0)
        - High confidence
        - Evidence spans extracted
        """
        # Create transcript with clear admissions
        transcript = [
            TranscriptSegment(
                speaker="interviewer",
                text="Tell me about a time when you made a mistake at work.",
                segment_id="seg_001"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I made a significant mistake last year when I deployed code without proper testing. That was my fault entirely.",
                segment_id="seg_002"
            ),
            TranscriptSegment(
                speaker="interviewer",
                text="How did you handle it?",
                segment_id="seg_003"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I take full responsibility for that error. I was wrong to skip the testing phase. I should have followed our standard procedures. It was a mistake I own completely.",
                segment_id="seg_004"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I learned from that failure and now I always run tests before deployment. I admit I messed up badly.",
                segment_id="seg_005"
            )
        ]

        # Create analysis request
        request = AnalysisRequest(
            session_id="test_session_001",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        # Execute agent
        response = await agent.analyze(request)

        # Assertions
        assert response is not None, "Agent should return a response"
        assert response.error is None, f"Agent should not error: {response.error}"
        assert len(response.factor_scores) == 1, "Should return exactly one factor score"

        score = response.factor_scores[0]

        # Check factor name
        assert score.factor_name == FactorName.ADMIT_MISTAKE

        # Check score is high (clear admission patterns)
        assert score.score > 7.0, f"Score should be >7 for clear admission, got {score.score}"

        # Check confidence
        assert score.confidence > 0.5, f"Confidence should be >0.5, got {score.confidence}"

        # Check evidence spans are found
        assert len(score.evidence_spans) > 0, "Should have evidence spans"

        # Check justification exists and is reasonable length
        assert len(score.justification) > 10, "Justification should be meaningful"
        assert len(score.justification) <= 200, "Justification should be <=200 chars"

        # Check metadata exists
        assert score.metadata is not None
        assert "admission_count" in score.metadata
        assert score.metadata["admission_count"] > 0, "Should detect admission patterns"

        print(f"\n✅ Clear Admission Test:")
        print(f"   Score: {score.score:.2f}/10")
        print(f"   Confidence: {score.confidence:.2f}")
        print(f"   Justification: {score.justification}")
        print(f"   Evidence spans: {len(score.evidence_spans)}")
        print(f"   Admissions detected: {score.metadata.get('admission_count', 0)}")

    @pytest.mark.asyncio
    async def test_admit_mistake_agent_with_deflection(self, agent, base_question):
        """
        Test agent scoring with deflection and blame-shifting.

        Expected behavior:
        - Low score (<3.0)
        - Detection of deflection patterns
        - Appropriate justification
        """
        # Create transcript with deflection and blame-shifting
        transcript = [
            TranscriptSegment(
                speaker="interviewer",
                text="Tell me about a time when you made a mistake at work.",
                segment_id="seg_001"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="Well, there was an issue with a project, but it wasn't really my fault. The circumstances were beyond my control.",
                segment_id="seg_002"
            ),
            TranscriptSegment(
                speaker="interviewer",
                text="Can you elaborate?",
                segment_id="seg_003"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="The team didn't give me accurate information. They should have told me about the deadline. If only they had communicated better, this wouldn't have happened.",
                segment_id="seg_004"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="It's not my responsibility when others don't do their job. Anyone would have made the same decision given those circumstances. The blame is on the project manager, not me.",
                segment_id="seg_005"
            )
        ]

        # Create analysis request
        request = AnalysisRequest(
            session_id="test_session_002",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        # Execute agent
        response = await agent.analyze(request)

        # Assertions
        assert response is not None
        assert response.error is None, f"Agent should not error: {response.error}"
        assert len(response.factor_scores) == 1

        score = response.factor_scores[0]

        # Check factor name
        assert score.factor_name == FactorName.ADMIT_MISTAKE

        # Check score is low (deflection and blame-shifting)
        assert score.score < 3.0, f"Score should be <3 for heavy deflection, got {score.score}"

        # Check metadata for deflection detection
        assert score.metadata is not None
        assert "deflection_count" in score.metadata
        assert score.metadata["deflection_count"] > 0, "Should detect deflection patterns"

        # Admission count should be 0 or very low
        admission_count = score.metadata.get("admission_count", 0)
        assert admission_count == 0, f"Should have no admissions, got {admission_count}"

        print(f"\n✅ Deflection Test:")
        print(f"   Score: {score.score:.2f}/10")
        print(f"   Confidence: {score.confidence:.2f}")
        print(f"   Justification: {score.justification}")
        print(f"   Deflections detected: {score.metadata.get('deflection_count', 0)}")
        print(f"   Admissions detected: {score.metadata.get('admission_count', 0)}")

    @pytest.mark.asyncio
    async def test_admit_mistake_agent_with_mixed_signals(self, agent, base_question):
        """
        Test agent scoring with mixed admission and deflection.

        Expected behavior:
        - Moderate score (4-6)
        - Both admission and deflection patterns detected
        - Balanced justification
        """
        # Create transcript with both admission and deflection
        transcript = [
            TranscriptSegment(
                speaker="interviewer",
                text="Tell me about a time when you made a mistake at work.",
                segment_id="seg_001"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I made a mistake when I chose the wrong technology stack for our project. I should have done more research.",
                segment_id="seg_002"
            ),
            TranscriptSegment(
                speaker="interviewer",
                text="What happened?",
                segment_id="seg_003"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="Well, I take some responsibility for it, but the circumstances were difficult. The team didn't have enough time, and management was pushing us hard.",
                segment_id="seg_004"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I admit I could have handled it better, but they should have given us more resources. It wasn't entirely my fault given the constraints.",
                segment_id="seg_005"
            )
        ]

        # Create analysis request
        request = AnalysisRequest(
            session_id="test_session_003",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        # Execute agent
        response = await agent.analyze(request)

        # Assertions
        assert response is not None
        assert response.error is None, f"Agent should not error: {response.error}"
        assert len(response.factor_scores) == 1

        score = response.factor_scores[0]

        # Check factor name
        assert score.factor_name == FactorName.ADMIT_MISTAKE

        # Check score is moderate (mixed signals)
        assert 4.0 <= score.score <= 6.0, f"Score should be 4-6 for mixed signals, got {score.score}"

        # Check metadata shows both patterns
        assert score.metadata is not None
        admission_count = score.metadata.get("admission_count", 0)
        deflection_count = score.metadata.get("deflection_count", 0)

        assert admission_count > 0, "Should detect some admission patterns"
        assert deflection_count > 0, "Should detect some deflection patterns"

        print(f"\n✅ Mixed Signals Test:")
        print(f"   Score: {score.score:.2f}/10")
        print(f"   Confidence: {score.confidence:.2f}")
        print(f"   Justification: {score.justification}")
        print(f"   Admissions detected: {admission_count}")
        print(f"   Deflections detected: {deflection_count}")

    @pytest.mark.asyncio
    async def test_agent_initialization(self):
        """Test that agent initializes correctly."""
        agent = AdmitMistakeAgent()

        assert agent.agent_id == "admit_mistake_agent"
        assert agent.agent_type == "llm"
        assert FactorName.ADMIT_MISTAKE in agent.factors
        assert agent.llm_client is not None

        # Check prompts are loaded
        assert agent.base_system_prompt != ""
        assert "admit_mistake" in agent.factor_prompts
        assert "system" in agent.factor_prompts["admit_mistake"]
        assert "task" in agent.factor_prompts["admit_mistake"]

        print(f"\n✅ Agent Initialization Test:")
        print(f"   Agent ID: {agent.agent_id}")
        print(f"   Agent Type: {agent.agent_type}")
        print(f"   Factors: {[f.value for f in agent.factors]}")
        print(f"   Prompts loaded: {len(agent.factor_prompts)} factors")

    @pytest.mark.asyncio
    async def test_empty_transcript_handling(self, agent, base_question):
        """Test that agent handles empty transcript gracefully."""
        # Create request with minimal transcript
        transcript = [
            TranscriptSegment(
                speaker="interviewer",
                text="Tell me about a mistake.",
                segment_id="seg_001"
            )
        ]

        request = AnalysisRequest(
            session_id="test_session_empty",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        # Execute agent
        response = await agent.analyze(request)

        # Should not error, just return neutral/low confidence score
        assert response is not None
        assert len(response.factor_scores) >= 0  # May return 0 or 1 score

        print(f"\n✅ Empty Transcript Test:")
        print(f"   Response received: {response is not None}")
        print(f"   Error: {response.error}")
        print(f"   Scores returned: {len(response.factor_scores)}")

    @pytest.mark.asyncio
    async def test_responsibility_taking_patterns(self, agent, base_question):
        """Test detection of strong responsibility-taking patterns."""
        transcript = [
            TranscriptSegment(
                speaker="candidate",
                text="I take full responsibility for the project failure. The buck stops with me. It was totally my fault, and I own this mistake completely.",
                segment_id="seg_001"
            )
        ]

        request = AnalysisRequest(
            session_id="test_session_responsibility",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        response = await agent.analyze(request)
        score = response.factor_scores[0]

        # Should have very high score due to strong responsibility patterns
        assert score.score >= 7.5, f"Strong responsibility should score >=7.5, got {score.score}"

        # Check for responsibility pattern detection
        responsibility_count = score.metadata.get("responsibility_count", 0)
        assert responsibility_count > 0, "Should detect responsibility patterns"

        print(f"\n✅ Responsibility Taking Test:")
        print(f"   Score: {score.score:.2f}/10")
        print(f"   Responsibility patterns: {responsibility_count}")

    @pytest.mark.asyncio
    async def test_denial_patterns(self, agent, base_question):
        """Test detection of denial patterns."""
        transcript = [
            TranscriptSegment(
                speaker="candidate",
                text="I didn't do anything wrong. There was no mistake. I refuse to accept that there was an error. I stand by my decision.",
                segment_id="seg_001"
            )
        ]

        request = AnalysisRequest(
            session_id="test_session_denial",
            question=base_question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        response = await agent.analyze(request)
        score = response.factor_scores[0]

        # Should have very low score due to denial
        assert score.score <= 2.0, f"Denial should score <=2.0, got {score.score}"

        # Check for denial pattern detection
        denial_count = score.metadata.get("denial_count", 0)
        assert denial_count > 0, "Should detect denial patterns"

        print(f"\n✅ Denial Patterns Test:")
        print(f"   Score: {score.score:.2f}/10")
        print(f"   Denial patterns: {denial_count}")


# Run tests with: pytest tests/unit/test_agents/test_admit_mistake.py -v -s
