# Interview Assessment API Documentation

## Overview

Complete REST API and WebSocket endpoints for the AI-powered interview assessment system with CORS support for Gradio frontend.

## Quick Start

### Start the API Server

```bash
# Development mode with auto-reload
python backend/api/main.py

# Production mode with uvicorn
uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
```

Server will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

### Test the API

```bash
# Run automated tests
python test_api.py
```

## Endpoints

### 1. POST /api/sessions/start

**Create a new interview session**

**Request:**
```json
{
  "candidate_name": "John Doe",
  "metadata": {
    "position": "Senior Engineer",
    "interviewer": "Jane Smith"
  }
}
```

**Response:**
```json
{
  "session_id": "session_20251003_123456_abc123",
  "first_question": {
    "question_id": "q1",
    "question_text": "1) Can you tell me...",
    "question_num": 0,
    "total_questions": 5
  },
  "status": "started"
}
```

### 2. POST /api/sessions/{session_id}/record

**Upload and transcribe audio recording**

**Request:** multipart/form-data
- `audio_file`: Audio file (MP3, WAV, etc.)
- `question_num`: Question number (0-indexed)

**Response:**
```json
{
  "transcript_text": "Candidate's response...",
  "audio_path": "/data/audio/.../question_0.mp3",
  "status": "transcribed"
}
```

### 3. POST /api/sessions/{session_id}/analyze

**Analyze transcript with AI agents**

**Request:**
```json
{
  "transcript_text": "Candidate response text...",
  "question_num": 0
}
```

**Response:**
```json
{
  "factor_scores": {
    "admit_mistake": {
      "score": 7.5,
      "confidence": 0.85,
      "justification": "Clear admission of mistakes",
      "agent_id": "admit_mistake_agent"
    },
    ...
  },
  "cumulative_scores": {
    "admit_mistake": {
      "average_score": 7.5,
      "average_confidence": 0.85,
      "question_count": 1,
      "total_evidence": 3,
      "min_score": 7.5,
      "max_score": 7.5
    },
    ...
  },
  "evidence": [
    {
      "factor": "admit_mistake",
      "text": "I made a mistake",
      "start_idx": 0,
      "end_idx": 15
    }
  ],
  "status": "analyzed"
}
```

### 4. GET /api/sessions/{session_id}/question/{num}

**Get question details with TTS audio**

**Response:**
```json
{
  "question_id": "q1",
  "question_text": "Tell me about...",
  "question_num": 0,
  "total_questions": 5,
  "audio_url": "/api/sessions/.../tts/0",
  "factors_targeted": ["admit_mistake", "feedback_acceptance"]
}
```

### 5. GET /api/sessions/{session_id}/progress

**Get current session progress**

**Response:**
```json
{
  "session_id": "session_...",
  "candidate_name": "John Doe",
  "current_question_num": 2,
  "total_questions": 5,
  "cumulative_scores": {
    "admit_mistake": {
      "average_score": 7.2,
      "average_confidence": 0.78,
      "question_count": 2,
      ...
    },
    ...
  },
  "status": "active"
}
```

### 6. GET /api/sessions/{session_id}/report/pdf

**Generate and download PDF report**

**Response:** PDF file download

Matches the exact format from the reference PDF with:
- Professional styling
- Blue accent color (#2E86AB)
- Dark theme
- Score tables and visualizations
- Question-by-question analysis

### 7. GET /api/sessions/{session_id}/report/html

**Generate and download HTML report**

**Response:** HTML file download

Web-friendly version of the interview report.

### 8. GET /api/sessions/{session_id}/audio/all

**Download all audio recordings as ZIP**

**Response:** ZIP file download

Contains all question audio files:
- `question_1.mp3`
- `question_2.mp3`
- etc.

### 9. WebSocket /api/ws/{session_id}/transcribe

**Real-time transcription via WebSocket**

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws/session_123/transcribe');

ws.onopen = () => {
  console.log('Connected');
  // Server sends confirmation
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'connected') {
    console.log('Ready to receive audio');
  }
  
  if (data.type === 'partial_transcript') {
    console.log('Partial:', data.text);
  }
  
  if (data.type === 'final_transcript') {
    console.log('Final:', data.text);
  }
};

// Send audio chunk
ws.send(audioChunk);  // Binary data

// Finalize
ws.send('finalize');  // Text command
```

**Messages:**

Connect confirmation:
```json
{
  "type": "connected",
  "session_id": "session_...",
  "status": "ready"
}
```

Partial transcript:
```json
{
  "type": "partial_transcript",
  "text": "I made a...",
  "is_final": false
}
```

Final transcript:
```json
{
  "type": "final_transcript",
  "text": "I made a mistake when...",
  "is_final": true
}
```

## CORS Configuration

The API has CORS enabled for the following origins:
- `http://localhost:7860` (Gradio default)
- `http://127.0.0.1:7860`
- `http://localhost:3000`
- `http://localhost:8000`
- `*` (all origins for development)

**For production:** Update CORS origins in `backend/api/main.py`:

```python
allow_origins=[
    "https://your-production-domain.com",
    "https://www.your-production-domain.com"
]
```

## Error Responses

All errors follow this format:

```json
{
  "error": "Error message",
  "details": "Detailed error information",
  "path": "/api/path/that/failed"
}
```

Common status codes:
- `400` - Bad request (invalid input)
- `404` - Resource not found (session/question)
- `500` - Server error (processing failed)

## Integration with Gradio

The Gradio frontend can call these endpoints directly:

```python
import requests

# Start session
response = requests.post(
    "http://localhost:8000/api/sessions/start",
    json={"candidate_name": "John Doe"}
)
session_id = response.json()["session_id"]

# Get progress (for live updates)
response = requests.get(
    f"http://localhost:8000/api/sessions/{session_id}/progress"
)
scores = response.json()["cumulative_scores"]

# Download PDF
response = requests.get(
    f"http://localhost:8000/api/sessions/{session_id}/report/pdf"
)
with open("report.pdf", "wb") as f:
    f.write(response.content)
```

## Health Check

```bash
curl http://localhost:8000/api/health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2025-10-03T12:00:00",
  "services": {
    "session_manager": "active",
    "report_generator": "active",
    "tts_service": "active",
    "agents": ["admit_mistake", "mind_change"]
  }
}
```

## Development

### API Documentation

Interactive API documentation available at:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

### Adding New Endpoints

1. Add route to `backend/api/routes/interview.py`:
```python
@router.get("/sessions/{session_id}/custom")
async def custom_endpoint(session_id: str):
    # Your logic here
    return {"status": "success"}
```

2. Test with curl:
```bash
curl http://localhost:8000/api/sessions/test_123/custom
```

### WebSocket Testing

Use `websocat` for WebSocket testing:

```bash
# Install websocat
cargo install websocat

# Connect
websocat ws://localhost:8000/api/ws/session_123/transcribe

# Send text
{"type": "test"}
```

## Deployment

### Production Server

```bash
# Install production server
pip install gunicorn

# Run with gunicorn
gunicorn backend.api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

### Docker

```dockerfile
FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Testing

Automated test suite:

```bash
# Run all tests
python test_api.py

# Test specific endpoint
curl -X POST http://localhost:8000/api/sessions/start \
  -H "Content-Type: application/json" \
  -d '{"candidate_name": "Test"}'
```

## Performance

- Session creation: ~50ms
- Analysis (2 agents): ~200-500ms
- PDF generation: ~100-200ms
- WebSocket latency: <10ms

## Security Notes

**For production:**

1. Add authentication:
```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

@router.post("/sessions/start")
async def start_session(
    request: StartSessionRequest,
    credentials = Depends(security)
):
    # Verify token
    pass
```

2. Rate limiting
3. Input validation
4. File upload limits
5. HTTPS only

## Troubleshooting

**"Connection refused"**
- Start API server: `python backend/api/main.py`

**"Session not found"**
- Session may have expired or wrong ID

**"TTS disabled"**
- Set `ELEVEN_API_KEY` environment variable

**"CORS error"**
- Check CORS origins in `backend/api/main.py`
- Ensure Gradio URL matches allowed origins
