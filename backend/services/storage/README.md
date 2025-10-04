# Session Manager Documentation

## Overview

The `SessionManager` class provides comprehensive interview session management with real-time score tracking, data persistence, and multi-session support.

## Features

### ✅ Multi-Session Support
- Create and manage multiple concurrent interview sessions
- Each session has a unique ID with timestamp
- Sessions tracked independently in memory and on disk

### ✅ Real-Time Score Tracking
- Calculate cumulative averages across all questions
- Track scores per factor (AdmitMistake, MindChange, etc.)
- Maintain confidence levels and evidence counts
- Compute min/max scores per factor

### ✅ Data Persistence
- Auto-save to JSON after each update
- Atomic file writes (temp file + rename)
- Load sessions from disk
- Thread-safe operations with async locks

### ✅ Session Data Structure

```python
InterviewSession:
  - session_id: Unique identifier
  - candidate_name: Candidate's name
  - start_time: ISO format timestamp
  - end_time: When session completed
  - status: "active" | "paused" | "completed"
  - current_question_num: Current question index
  - questions: List[QuestionData]
  - cumulative_scores: Aggregated factor scores
  - metadata: Additional info (interviewer, position, etc.)

QuestionData:
  - question_num: Question index
  - question: InterviewQuestion object
  - transcript: List[TranscriptSegment]
  - audio_file: Path to recording
  - response_text: Candidate's response
  - analysis_results: List[AgentResponse]
  - factor_scores: Dict[factor_name, FactorScore]
  - timestamp: When question was added
```

## Usage Examples

### Basic Workflow

```python
from backend.services.storage.session_manager import SessionManager
from backend.models.schemas import InterviewQuestion, FactorName

# Initialize manager
manager = SessionManager(storage_dir="./data/sessions")

# Create session
session_id = await manager.create_session(
    candidate_name="John Doe",
    metadata={"position": "Senior Engineer", "interviewer": "Jane"}
)

# Add question
question = InterviewQuestion(
    question_id="q1",
    question_text="Tell me about a time you made a mistake.",
    context="Behavioral interview",
    factors_targeted=[FactorName.ADMIT_MISTAKE]
)
await manager.add_question(session_id, question, question_num=0)

# Update transcript
transcript = [
    TranscriptSegment(speaker="interviewer", text="...", segment_id="seg_001"),
    TranscriptSegment(speaker="candidate", text="...", segment_id="seg_002")
]
await manager.update_transcript(session_id, 0, transcript)

# Update scores (from agent analysis)
await manager.update_scores(session_id, 0, agent_responses)

# Get live progress
progress = await manager.get_session_progress(session_id)
print(f"Current question: {progress['current_question_num']}")
print(f"Cumulative scores: {progress['cumulative_scores']}")

# Complete session
await manager.complete_session(session_id)

# Export for reporting
data = await manager.export_session_data(session_id)
```

### Real-Time Score Display

```python
# Get cumulative scores for "Live Progress" display
cumulative = await manager.calculate_cumulative_scores(session_id)

# Example output:
{
    "admit_mistake": {
        "average_score": 7.2,
        "average_confidence": 0.78,
        "question_count": 5,
        "total_evidence": 12,
        "min_score": 5.5,
        "max_score": 9.0
    },
    "mind_change": {
        "average_score": 6.8,
        ...
    }
}
```

### Session Persistence

```python
# Sessions auto-save to JSON files in storage_dir
# File format: {session_id}.json

# Load existing session
session = await manager.load_session("session_20251003_111156_abc123")

# List all sessions
sessions = manager.list_sessions()
for s in sessions:
    print(f"{s['candidate_name']}: {s['status']} ({s['questions_count']} questions)")
```

## Key Methods

### Session Management
- `create_session(candidate_name, metadata)` → session_id
- `complete_session(session_id)` → Mark as completed
- `pause_session(session_id)` → Pause interview
- `resume_session(session_id)` → Resume interview
- `delete_session(session_id)` → Remove from memory and disk
- `get_session(session_id)` → Get InterviewSession object
- `list_sessions()` → List all sessions with summaries

### Data Updates
- `add_question(session_id, question, question_num)` → Add question to session
- `update_transcript(session_id, question_num, transcript)` → Update transcript
- `update_scores(session_id, question_num, agent_responses)` → Update factor scores
- `update_audio_file(session_id, question_num, audio_path)` → Set audio file path

### Score Tracking
- `calculate_cumulative_scores(session_id)` → Get factor averages
- `get_session_progress(session_id)` → Get current progress
- `get_latest_scores(session_id, question_num)` → Get scores for specific question

### Data Export
- `export_session_data(session_id)` → Complete session data for reports
- Auto-saves to JSON after each update

## Cumulative Score Calculation

The session manager automatically calculates cumulative scores across all questions:

1. **Aggregation**: Collects all scores for each factor across all answered questions
2. **Averaging**: Computes mean score and confidence
3. **Statistics**: Tracks min/max, evidence count, question count
4. **Real-time**: Recalculated after each score update

This powers the "Live Progress" display showing:
- Cumulative Avg: X.XX / 10
- Factor-by-factor breakdown

## Thread Safety

All operations use async locks to ensure thread-safe concurrent access:
- Multiple sessions can be managed simultaneously
- Updates are atomic
- File writes use temp-file-rename pattern

## Error Handling

```python
try:
    await manager.update_scores(session_id, question_num, responses)
except ValueError as e:
    # Session or question not found
    print(f"Error: {e}")
```

## Storage Format

Sessions are saved as JSON files with full data:

```json
{
  "session_id": "session_20251003_111156_abc123",
  "candidate_name": "John Doe",
  "start_time": "2025-10-03T11:11:56.344984",
  "end_time": null,
  "status": "active",
  "current_question_num": 2,
  "questions": [...],
  "cumulative_scores": {...},
  "metadata": {...}
}
```

## Integration with UI

The session manager integrates with Gradio interface:

```python
# In Gradio app
session_manager = SessionManager()

def start_interview(candidate_name):
    session_id = await session_manager.create_session(candidate_name)
    return session_id

def update_live_progress(session_id):
    progress = await session_manager.get_session_progress(session_id)
    
    # Update UI with cumulative scores
    avg_score = calculate_overall_average(progress['cumulative_scores'])
    factor_table = format_factor_table(progress['cumulative_scores'])
    
    return avg_score, factor_table
```

## Testing

Run the test suite:

```bash
python /tmp/test_session_manager.py
```

Expected output:
```
🧪 Testing SessionManager...
✅ Created manager: SessionManager(active_sessions=0, ...)
✅ Created session: session_...
✅ Added question 0
✅ Updated transcript
✅ Updated scores
✅ Cumulative scores: {'admit_mistake': {...}}
✅ Progress: {...}
✅ Exported data: 9 keys
✅ Completed session
🎉 All tests passed!
```

## Configuration

```python
# Default configuration
manager = SessionManager(
    storage_dir="./data/sessions",  # Where to store session files
    auto_save=True  # Auto-save after each update
)

# Custom configuration
manager = SessionManager(
    storage_dir="/custom/path/sessions",
    auto_save=False  # Manual save control
)
```
