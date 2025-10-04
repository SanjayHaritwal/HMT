# Report Generator Documentation

## Overview

The `ReportGenerator` class creates professional PDF reports for interview analysis that **exactly match** the provided reference PDF format.

## Features

### ✅ Exact Format Matching
- Professional header with candidate name and timestamp
- Blue accent color scheme (#2E86AB)
- Dark theme with card-style sections
- Visual score bars with gradient colors
- Professional typography and spacing

### ✅ Report Sections

1. **Header Section**
   - Title: "Comprehensive Interview Analysis"
   - Subtitle with candidate name and generation timestamp
   - Professional blue accent styling

2. **Core Behavioral Traits**
   - Large humility score display (X.X/10)
   - Lists all factors averaged
   - Card-style background

3. **LLM Agents - Detailed Scores Table**
   - Three-column table: Agent | Score | Evidence
   - All 10 factors with average scores
   - Evidence quotes from candidate responses
   - Alternating row colors for readability

4. **Aggregate Scores**
   - Learning (final): Avg of LearnerMindset, KnowItAll
   - Feedback (final): Avg of FeedbackAcceptance, PraiseHandling, ShareCredit
   - Side-by-side card display

5. **Detailed Response Analysis**
   - Question-by-question breakdown
   - Candidate response text
   - Three metrics per question:
     - Humility score with parser notes (I/We counts)
     - Learning indicator
     - Feedback suggestions
   - Card-style metric boxes

### ✅ Visual Elements

- **Color Scheme**:
  - Primary Blue: #2E86AB
  - Dark Background: #1A1A1A, #0D0D0D
  - Card Background: #2A2A2A
  - Text Light: #E0E0E0
  - Text Dim: #A0A0A0
  - Score colors: Red (low) → Orange (mid) → Green (high)

- **Score Bars**: Gradient fill based on score value
- **Typography**: Helvetica font family, professional sizing
- **Spacing**: Consistent margins and padding

## Usage

### Basic Usage

```python
from backend.services.reporting.report_generator import ReportGenerator
from backend.services.storage.session_manager import SessionManager

# Initialize
generator = ReportGenerator()
session_manager = SessionManager()

# Get session data
session_data = await session_manager.export_session_data(session_id)

# Generate PDF
pdf_path = generator.generate_report(
    session_data=session_data,
    output_path="./reports/interview_report.pdf"
)

print(f"Generated: {pdf_path}")
```

### Input Data Format

The generator expects session data from `SessionManager.export_session_data()`:

```python
{
    "session_id": "session_...",
    "candidate_name": "John Doe",
    "start_time": "2025-10-03T10:00:00",
    "end_time": "2025-10-03T11:30:00",
    "status": "completed",
    "cumulative_scores": {
        "admit_mistake": {
            "average_score": 7.5,
            "average_confidence": 0.85,
            "question_count": 5
        },
        ...
    },
    "questions": [
        {
            "question_num": 0,
            "question": {
                "question_text": "Tell me about a mistake...",
                ...
            },
            "response_text": "Candidate response...",
            "factor_scores": {
                "admit_mistake": {
                    "score": 7.5,
                    "confidence": 0.85,
                    "justification": "Clear admission",
                    "evidence_spans": [...]
                }
            }
        },
        ...
    ]
}
```

### Output

Generates a professional PDF with:
- Letter size (8.5" × 11")
- 0.75" margins
- Professional formatting
- Matching reference PDF style

## Color Scheme

The report uses a dark theme with blue accents:

```python
COLORS = {
    'primary_blue': '#2E86AB',      # Headers, titles
    'dark_bg': '#1A1A1A',           # Main background
    'darker_bg': '#0D0D0D',         # Alternating rows
    'card_bg': '#2A2A2A',           # Card backgrounds
    'text_light': '#E0E0E0',        # Main text
    'text_dim': '#A0A0A0',          # Secondary text
    'score_low': '#EF5350',         # Red for low scores
    'score_mid': '#FFA726',         # Orange for mid scores
    'score_high': '#66BB6A',        # Green for high scores
}
```

## Score Calculation

### Humility Score
Average of 8 factors:
- AdmitMistake
- MindChange
- LearnerMindset
- BragFlag
- BlameShift
- KnowItAll
- FeedbackAcceptance
- SupportGrowth

### Learning Score
Average of:
- LearnerMindset
- KnowItAll

### Feedback Score
Average of:
- FeedbackAcceptance
- PraiseHandling
- ShareCredit

## Customization

### Custom Styles

You can modify the color scheme or styles:

```python
generator = ReportGenerator()

# Modify colors (before generating)
generator.COLORS['primary_blue'] = HexColor('#3498DB')

# Generate with custom colors
pdf_path = generator.generate_report(session_data, output_path)
```

### Custom Factor Names

```python
generator.FACTOR_NAMES['admit_mistake'] = 'Mistake Admission'
```

## Integration Example

### Complete Workflow

```python
from backend.services.storage.session_manager import SessionManager
from backend.services.reporting.report_generator import ReportGenerator
from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent

# 1. Create session
manager = SessionManager()
session_id = await manager.create_session("John Doe")

# 2. Add questions and analyze
agent = AdmitMistakeAgent()
for q_num, question in enumerate(questions):
    await manager.add_question(session_id, question, q_num)
    
    # Get transcript (from STT)
    transcript = get_transcript()
    await manager.update_transcript(session_id, q_num, transcript)
    
    # Analyze
    request = AnalysisRequest(...)
    response = await agent.analyze(request)
    await manager.update_scores(session_id, q_num, [response])

# 3. Complete session
await manager.complete_session(session_id)

# 4. Generate report
generator = ReportGenerator()
session_data = await manager.export_session_data(session_id)
pdf_path = generator.generate_report(
    session_data,
    f"./reports/{session_id}.pdf"
)

print(f"Report: {pdf_path}")
```

## Testing

Run the test script:

```bash
python /tmp/test_report_generator.py
```

Expected output:
```
🧪 Testing PDF Report Generator...
✅ Created generator: ReportGenerator(format=PDF, style=professional)
✅ Generated PDF report: /tmp/test_interview_report.pdf
📄 File size: 4.8 KB
🎉 Report generated successfully!
```

## Format Details

### Page Layout
- Page size: Letter (8.5" × 11")
- Top margin: 0.75"
- Bottom margin: 0.75"
- Left margin: 0.75"
- Right margin: 0.75"

### Typography
- Title: 28pt, Helvetica-Bold, Blue
- Section headers: 20pt, Helvetica-Bold, Blue
- Question text: 13pt, Helvetica-Bold, Blue
- Body text: 10pt, Helvetica, Light gray
- Evidence: 9pt, Helvetica, Dim gray

### Tables
- Header row: Dark background, bold text
- Data rows: Alternating dark backgrounds
- Grid lines: Dim gray borders
- Cell padding: 8-12pt

### Score Display
- Large scores: 36pt, colored by value
- Metric scores: 12pt, bold
- Score bars: Gradient fill (0-100% width)

## Dependencies

Required packages:
- reportlab
- Python 3.8+

## Error Handling

```python
try:
    pdf_path = generator.generate_report(session_data, output_path)
except Exception as e:
    logger.error(f"Report generation failed: {e}")
```

## Performance

- Typical report: ~5KB for 5 questions
- Generation time: <1 second
- Memory efficient (streaming writes)

## Future Enhancements

Potential additions:
- HTML report generation (web view)
- Chart/graph visualizations
- Multi-language support
- Custom branding/logos
- Excel export option
