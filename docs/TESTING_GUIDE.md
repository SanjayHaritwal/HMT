# Testing Guide for AHP Humility Interview System

## Overview
This guide provides comprehensive instructions for testing the complete interview system.

---

## Quick Start

### 1. Verify Complete Flow
```bash
python scripts/verify_complete_flow.py
```

This tests the entire interview process from start to finish.

### 2. Test Scoring Accuracy
```bash
python tests/test_scoring_accuracy.py
```

This validates that the scoring system correctly differentiates between answer qualities.

---

## Test 1: Complete Flow Verification

### Purpose
Verifies that the entire interview workflow functions correctly:
- Session creation
- Question navigation (1→2→3→4→5)
- Answer processing
- Score generation
- Report exports (PDF, Audio ZIP, JSON, CSV)

### Running the Test
```bash
python scripts/verify_complete_flow.py
```

### Expected Output
```
================================================================================
COMPLETE FLOW VERIFICATION
================================================================================

✅ Test 1: Start Interview
   Session ID: session_20251004_123456_abc123
   ✅ Session created successfully

✅ Test 2: Process Question 1
   Transcript: I received feedback about being too detailed in my reports...
   Status: ✓ Analysis complete: All 10 agents processed successfully
   ✅ Scores generated: 10 factors analyzed

   Navigating to question 2...
   ✅ Correct question number: Q2

✅ Test 3: Process Question 2
   [... continues for Q2-Q5 ...]

✅ Test 7: Generate PDF Report
   ✅ PDF saved: ./data/reports/session_..._complete.pdf

✅ Test 8: Export Audio Recordings
   ✅ Audio ZIP saved: ./data/reports/session_..._recordings.zip

✅ Test 9: Export JSON
   ✅ JSON saved: ./data/reports/session_....json

✅ Test 10: Export CSV
   ✅ CSV saved: ./data/reports/session_..._scores.csv

================================================================================
VERIFICATION SUMMARY
================================================================================

Results: 15/15 tests passed (100.0%)

🎉 ALL TESTS PASSED! The complete flow is working correctly.

✅ Verified:
   • Session creation
   • Question navigation (1→2→3→4→5)
   • Answer processing with transcripts
   • Score generation for all questions
   • PDF report generation
   • Audio ZIP export
   • JSON/CSV data export
```

### What It Tests
| Test | Description | Expected Result |
|------|-------------|-----------------|
| Session Creation | Start interview with candidate name | Session ID returned |
| Q1-Q5 Processing | Process each question with sample answer | Transcript + scores generated |
| Navigation | Move from Q1→Q2→Q3→Q4→Q5 | Correct sequence maintained |
| PDF Export | Generate complete interview report | PDF file created |
| Audio ZIP | Export all audio recordings | ZIP file with 5 recordings |
| JSON Export | Export raw session data | JSON file created |
| CSV Export | Export scores table | CSV file created |

---

## Test 2: Scoring Accuracy Validation

### Purpose
Validates that the scoring system accurately differentiates between different answer qualities from poor to excellent.

### Running the Test
```bash
python tests/test_scoring_accuracy.py
```

### Expected Output
```
================================================================================
SCORING ACCURACY VALIDATION TEST SUITE
================================================================================

🔧 Initializing test components...
✅ Initialized with 10 agents

Testing various answer qualities...

📝 Testing: EXCELLENT ADMIT MISTAKE
   Expected range: 7.5 - 10.0
   Actual score: 8.34
   Status: ✅ PASS
   Top 3 factors:
      - admit_mistake: 8.5 (conf: 0.85)
      - learner_mindset: 8.2 (conf: 0.80)
      - feedback_acceptance: 8.0 (conf: 0.78)

📝 Testing: GOOD FEEDBACK ACCEPTANCE
   Expected range: 6.0 - 8.0
   Actual score: 6.87
   Status: ✅ PASS
   Top 3 factors:
      - feedback_acceptance: 7.5 (conf: 0.82)
      - mind_change: 6.8 (conf: 0.75)
      - learner_mindset: 6.5 (conf: 0.72)

📝 Testing: POOR BLAME SHIFTING
   Expected range: 1.0 - 3.5
   Actual score: 2.45
   Status: ✅ PASS
   Top 3 factors:
      - blame_shift: 2.0 (conf: 0.88)
      - admit_mistake: 2.5 (conf: 0.75)
      - feedback_acceptance: 3.0 (conf: 0.70)

[... continues for all 10 test cases ...]

================================================================================
TEST SUMMARY
================================================================================

Results: 10/10 tests passed (100.0%)

Answer Type                    Expected        Actual     Status
----------------------------------------------------------------------
Excellent Admit Mistake        7.5 - 10.0      8.34       ✅ PASS
Good Feedback Acceptance       6.0 - 8.0       6.87       ✅ PASS
Moderate Team Collaboration    4.0 - 6.0       4.92       ✅ PASS
Poor Blame Shifting            1.0 - 3.5       2.45       ✅ PASS
Irrelevant Off Topic           2.0 - 5.0       3.12       ✅ PASS
Arrogant Know It All           1.0 - 3.0       1.78       ✅ PASS
Defensive Feedback Rejection   1.5 - 3.5       2.23       ✅ PASS
Growth Minded Learning Focus   7.0 - 9.5       8.56       ✅ PASS
Balanced Realistic             5.5 - 7.5       6.45       ✅ PASS
Evasive Non Committal          2.5 - 4.5       3.34       ✅ PASS

📊 INSIGHTS:
   Score range: 1.78 to 8.56 (span: 6.78)
   ✅ Good differentiation: Scores span a wide range

   ✅ All answer types scored within acceptable ranges

💾 Detailed results saved to: test_results_scoring_accuracy.json
```

### Test Cases Explained

#### 1. **Excellent - Admit Mistake** (Expected: 7.5-10.0)
- **Content**: Detailed admission of error, immediate action, learning, prevention
- **Tests**: Full accountability, growth mindset, corrective action

#### 2. **Good - Feedback Acceptance** (Expected: 6.0-8.0)
- **Content**: Initial defensiveness, reflection, acceptance, improvement
- **Tests**: Openness to feedback, willingness to change

#### 3. **Moderate - Team Collaboration** (Expected: 4.0-6.0)
- **Content**: Mixed outcomes, some effort, vague details
- **Tests**: Baseline collaboration without standout humility

#### 4. **Poor - Blame Shifting** (Expected: 1.0-3.5)
- **Content**: External attribution, no personal responsibility
- **Tests**: Detection of blame-shifting behavior

#### 5. **Irrelevant - Off Topic** (Expected: 2.0-5.0)
- **Content**: Doesn't answer question, no humility signals
- **Tests**: Handling of non-responsive answers

#### 6. **Arrogant - Know It All** (Expected: 1.0-3.0)
- **Content**: Superiority, dismissal of others, no learning needs
- **Tests**: Detection of arrogance and lack of humility

#### 7. **Defensive - Feedback Rejection** (Expected: 1.5-3.5)
- **Content**: Dismisses feedback, blames others, closed mindset
- **Tests**: Defensiveness and rejection of growth

#### 8. **Growth Minded - Learning Focus** (Expected: 7.0-9.5)
- **Content**: Active learning, seeking feedback, continuous improvement
- **Tests**: Strong growth mindset indicators

#### 9. **Balanced - Realistic** (Expected: 5.5-7.5)
- **Content**: Acknowledges both successes and areas for improvement
- **Tests**: Balanced self-assessment

#### 10. **Evasive - Non Committal** (Expected: 2.5-4.5)
- **Content**: Vague, avoids specifics, no clear stance
- **Tests**: Lack of concrete examples and commitment

---

## Manual Testing with Real Interview

### Prerequisites
1. Valid OpenAI API key set:
   ```bash
   export OPENAI_API_KEY='your-key-here'
   ```

2. Start the application:
   ```bash
   python frontend/interview_app_enhanced.py
   ```

### Test Procedure

#### Step 1: Start Interview
1. Enter candidate name
2. Click "Start Interview"
3. ✅ Verify: Session ID appears, Q1 displays

#### Step 2: Answer Q1
1. Click microphone to record
2. Speak answer (e.g., "I received feedback about my code being hard to read. I learned to use better comments and simpler logic.")
3. Click Submit
4. ✅ Verify:
   - Transcript shows your actual words (not fallback)
   - Status: "✓ Analysis complete: All 10 agents processed successfully"
   - Scores table shows 10 factors
   - Radar chart displays
   - Trend chart shows Q1 point

#### Step 3: Navigate to Q2
1. Click "Next Question"
2. ✅ Verify:
   - Display shows "Question 2 of 5"
   - Question text changes
   - Previous transcript clears

#### Step 4: Complete Q2-Q5
1. Repeat Step 2 for each question
2. ✅ Verify: Question counter goes 2→3→4→5 (not 2→4→6)

#### Step 5: Generate Reports
1. Click "📄 Generate PDF Report"
2. ✅ Verify: PDF downloads with all 5 questions
3. Click "🎵 Download Recordings"
4. ✅ Verify: ZIP contains 5 audio files
5. Click "📋 Export JSON"
6. ✅ Verify: JSON file downloads
7. Click "📊 Export CSV"
8. ✅ Verify: CSV file downloads

---

## Interpreting Test Results

### Complete Flow Test
- **100% Pass**: All features working correctly
- **80-99% Pass**: Core features work, minor issues (e.g., audio export)
- **<80% Pass**: Critical issues need fixing

### Scoring Accuracy Test
- **100% Pass**: Scoring system accurately differentiates quality
- **80-99% Pass**: Most cases scored correctly, edge cases may need tuning
- **<80% Pass**: Scoring algorithm needs review

---

## Troubleshooting

### Complete Flow Test Failures

**Issue**: "Session creation failed"
```
Solution: Check that all services initialize:
- STT service
- Agent manager (10 agents)
- Scoring aggregator
```

**Issue**: "Question number mismatch"
```
Solution: Verify process_answer_wrapper returns (result + (q_num,))
NOT (result + (q_num + 1,))
```

**Issue**: "No scores generated"
```
Solution:
1. Check OPENAI_API_KEY is valid
2. Verify agent_manager.analyze_all() runs
3. Check scoring_aggregator.calculate_humility_score() completes
```

**Issue**: "PDF generation failed"
```
Solution:
1. Verify report_generator is initialized
2. Check ./data/reports/ directory exists
3. Review PDF generation logs for specific errors
```

### Scoring Accuracy Test Failures

**Issue**: "Excellent answer scored too low"
```
Possible causes:
- Agent weights may be misconfigured
- Evidence extraction not working
- Confidence thresholds too strict
```

**Issue**: "Poor answer scored too high"
```
Possible causes:
- Negative indicators (brag_flag, blame_shift, know_it_all) not weighted enough
- Rule-based scoring too lenient
- Need to adjust scoring formula
```

**Issue**: "Limited differentiation"
```
Possible causes:
- All scores too similar (clustering around 5.0)
- Agents not using full 0-10 scale
- Need to increase score variance
```

---

## Continuous Integration

### GitHub Actions Example
```yaml
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v2

    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt

    - name: Run Complete Flow Test
      env:
        OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      run: |
        python scripts/verify_complete_flow.py

    - name: Run Scoring Accuracy Test
      env:
        OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      run: |
        python tests/test_scoring_accuracy.py
```

---

## Performance Benchmarks

### Expected Test Durations
| Test | Duration | Notes |
|------|----------|-------|
| Complete Flow | 2-5 minutes | Depends on API latency |
| Scoring Accuracy | 3-7 minutes | 10 test cases, each with 10 agents |

### Success Criteria
- **Complete Flow**: 100% pass rate
- **Scoring Accuracy**: ≥90% pass rate (9/10 cases)
- **Score Differentiation**: Range > 5 points
- **API Reliability**: <5% error rate

---

## Next Steps After Testing

### If All Tests Pass ✅
1. Run manual testing with real interview
2. Conduct user acceptance testing
3. Deploy to production
4. Monitor real-world usage

### If Tests Fail ❌
1. Review detailed logs in test output
2. Check specific failure messages
3. Fix identified issues
4. Re-run tests to verify fixes
5. Document any known limitations

---

## Additional Resources

- **Phase 3 Test Suite**: `docs/PHASE3_TEST_SUITE.md`
- **Phase 4 Verification**: `docs/PHASE4_FINAL_VERIFICATION.md`
- **API Documentation**: Check OpenAI Whisper and GPT-4 docs
- **Issue Reporting**: Create GitHub issue with test output

---

**Last Updated**: 2025-10-04
**Version**: 1.0
**Status**: Ready for Testing ✅
