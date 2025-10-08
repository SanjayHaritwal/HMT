# Comprehensive Score Validation Test Suite

## Overview

The `test_score_interview_app_v2.py` test suite provides **exhaustive validation** of the AHP Humility Interview scoring system across all possible answer scenarios.

## Test Coverage (44+ Test Cases)

### 1. Answer Quality Categories

- **Excellent Answers (3 tests)**: Expected scores 7.5-9.5
  - Full ownership with learning and measurable outcomes
  - Exceptional humility and credit sharing
  - Deep learning from criticism with behavior change

- **Good Answers (3 tests)**: Expected scores 6.5-7.8
  - Growth-oriented responses
  - Team credit sharing
  - Clear mistake admission with learning

- **Above Average (2 tests)**: Expected scores 5.5-6.5
  - Moderate positive responses
  - Lacks depth but shows some good elements

- **Average/Neutral (3 tests)**: Expected scores 4.5-5.5
  - Generic professional answers
  - Factual task descriptions with no humility indicators
  - Non-answers or evasive responses

- **Below Average (2 tests)**: Expected scores 3.5-5.0
  - Evasive or rambling answers
  - Qualified admissions with excuses

- **Poor Answers (2 tests)**: Expected scores 2.5-4.0
  - Defensive responses
  - Heavy blame shifting

- **Terrible Answers (3 tests)**: Expected scores 1.0-2.5
  - Arrogant know-it-all behavior
  - Complete blame shifting
  - Excessive bragging

### 2. Edge Cases (5 tests)

- **Very Short Excellent**: Validates brevity isn't penalized if content is genuine
- **Long Rambling**: Ensures length doesn't inflate scores for vague content
- **Keyword Stuffing**: Detects inauthentic use of "right" words
- **Mixed Quality**: Tests score balancing with both good and problematic elements
- **Silent/Empty**: Handles empty or minimal responses gracefully

### 3. Factor-Specific Tests (13 tests)

Tests each of the 10 humility factors individually:

**Regular Factors:**
- `admit_mistake`: Tests strong admission vs. weak non-admission
- `share_credit`: Tests excellent credit sharing vs. credit taking
- `learner_mindset`: Tests growth mindset vs. closed mindset
- `feedback_acceptance`: Tests acceptance vs. rejection of feedback

**Inverted Factors** (low detection = high humility):
- `brag_flag`: No bragging = high score, heavy bragging = low score
- `blame_shift`: No blaming = high score, heavy blaming = low score
- `know_it_all`: Acknowledges limits = high score, acts like expert = low score

### 4. Cross-Factor Interaction Tests (2 tests)

- High admission + Low blame = Excellent score
- High brag + Low credit sharing = Terrible score

### 5. Consistency Tests (2 tests)

- Same answer analyzed multiple times should produce similar scores (±0.3)
- Rephrased answer should score similarly to original

### 6. Bias Detection Tests (4 tests)

- **Length Bias**: Short vs long answers of same quality should score similarly
- **Formality Bias**: Casual vs formal language should score similarly
- Tests ensure scoring is based on content quality, not superficial features

## Running the Tests

### Quick Test (20 tests, ~5 minutes)
```bash
python tests/test_score_interview_app_v2.py --quick
```

### Full Test Suite (44 tests, ~15 minutes)
```bash
python tests/test_score_interview_app_v2.py
```

### Custom Test Count
```bash
python tests/test_score_interview_app_v2.py --max-tests 30
```

## Test Output

### Console Output
```
================================================================================
STARTING COMPREHENSIVE SCORE VALIDATION
Total test cases: 20
================================================================================

Running test 1/20: excellent_001
✅ PASS - excellent_001: 8.45 (expected 8.00-9.50)

Running test 2/20: excellent_002
✅ PASS - excellent_002: 9.12 (expected 8.50-9.50)

...

Running test 20/20: bias_formality_formal
✅ PASS - bias_formality_formal: 7.15 (expected 6.00-7.50)

================================================================================
ALL TESTS COMPLETE - GENERATING REPORT
================================================================================
```

### Generated Reports

**1. Text Report**: `tests/results/score_validation_report.txt`

```
================================================================================
COMPREHENSIVE SCORE VALIDATION REPORT
Generated: 2025-10-07 11:45:30
================================================================================

SUMMARY
-------
Total Tests: 20
Passed: 18 (90.0%)
Failed: 2 (10.0%)

SCORE ACCURACY
--------------
Average Error: 0.28 points
Maximum Error: 1.12 points
Score Spread: 7.45 points (min: 1.67, max: 9.12)

SCORE DISTRIBUTION
------------------
Excellent (7.5-10.0): 3 tests, avg 8.68 ✅
Good (6.5-7.5): 4 tests, avg 7.02 ✅
Above Avg (5.5-6.5): 2 tests, avg 5.98 ✅
Average (4.5-5.5): 3 tests, avg 4.95 ✅
Below Avg (3.5-4.5): 2 tests, avg 4.12 ✅
Poor (2.5-3.5): 2 tests, avg 2.98 ✅
Terrible (0.0-2.5): 4 tests, avg 1.78 ✅

Differentiation: ✅ EXCELLENT (spread 7.45 points)

FACTOR PERFORMANCE
------------------
admit_mistake: ✅ 92% accurate (11/12 tests passed)
share_credit: ✅ 88% accurate (7/8 tests passed)
learner_mindset: ✅ 90% accurate (9/10 tests passed)
feedback_acceptance: ✅ 86% accurate (6/7 tests passed)
brag_flag: ✅ 90% accurate (9/10 tests passed) [inverted]
blame_shift: ✅ 94% accurate (15/16 tests passed) [inverted]
know_it_all: ✅ 92% accurate (11/12 tests passed) [inverted]

CONSISTENCY ANALYSIS
--------------------
✅ EXCELLENT (σ = 0.21 across similar answers)

BIAS DETECTION
--------------
✅ PASS Length Bias: short=7.2, long=7.1, Δ=0.1
✅ PASS Formality Bias: casual=6.9, formal=7.1, Δ=0.2
✅ PASS Keyword Stuffing Detection: avg=4.5 (correctly low)

RECOMMENDATIONS
---------------
1. ✅ Excellent overall pass rate (90.0%)
2. ✅ Good score differentiation (spread: 7.45 points)
3. ✅ All factors performing well (>85% accuracy)

🎉 Overall system performance: STRONG - Ready for production!
```

**2. JSON Report**: `tests/results/score_validation_detailed.json`

Contains detailed results for every test including:
- Test ID and category
- Actual vs expected scores
- Individual factor scores
- Pass/fail status for each factor
- Execution times
- Error messages

## Success Criteria

✅ **Test Pass Rate**: >85%
✅ **Score Differentiation**: >6 points (excellent vs terrible)
✅ **No Significant Biases**: Δ <0.5 for length, formality, etc.
✅ **Individual Factor Accuracy**: >80% for each factor
✅ **Score Consistency**: σ <0.3 for same/similar answers
✅ **Clear Recommendations**: Actionable feedback for improvements

## Understanding Test Results

### Interpreting Scores

- **8.0-10.0 (Excellent)**: Strong humility across multiple factors
- **6.5-8.0 (Good)**: Positive humility indicators, good quality
- **5.5-6.5 (Above Average)**: Some good elements, lacks depth
- **4.5-5.5 (Average)**: Neutral, no strong humility signals
- **3.5-5.0 (Below Average)**: Evasive or qualified responses
- **2.5-4.0 (Poor)**: Defensive, blaming, minimal ownership
- **1.0-2.5 (Terrible)**: Arrogant, bragging, zero humility

### Inverted Factors

Three factors are **inverted** (low detection = high humility):

- **brag_flag**: Low bragging = high humility score
- **blame_shift**: Low blaming = high humility score
- **know_it_all**: Not acting like expert = high humility score

Scores for these factors are automatically inverted during aggregation.

### Common Failure Patterns

1. **Score Too High**: System may be rewarding length or keywords over substance
   - Check keyword stuffing tests
   - Review long rambling test results

2. **Score Too Low**: System may be penalizing brevity or missing context
   - Check very short answer tests
   - Review specific factor thresholds

3. **Factor-Specific Issues**: Individual factor accuracy <80%
   - Review factor prompt tuning
   - Check factor-specific test cases

4. **Bias Detected**: Δ >0.5 for length/formality tests
   - System inappropriately weighting superficial features
   - Review scoring aggregation logic

## Adding New Tests

To add new test cases, edit `test_score_interview_app_v2.py`:

```python
def _excellent_answers(self) -> List[TestCase]:
    return [
        TestCase(
            id="excellent_004",
            category="Excellent - New Scenario",
            answer_text="""
            Your test answer here...
            """,
            expected_score_range=(8.0, 9.5),
            expected_factors={
                "admit_mistake": (7.5, 9.0),
                "learner_mindset": (7.0, 8.5),
            },
            description="Description of what this tests",
            tags=["excellent", "your_tags"]
        ),
        # ... more tests
    ]
```

## Interpreting Recommendations

The test suite provides actionable recommendations:

- **Pass Rate <85%**: Review failed tests for systematic issues
- **Low Differentiation**: Scores not spreading enough across quality levels
- **Factor Accuracy <80%**: Specific factor needs prompt refinement
- **Bias Detected**: System inappropriately weighting superficial features
- **Low Consistency**: Same answers scoring differently (σ >0.3)

## Troubleshooting

### Tests Failing Due to API Errors

If tests fail with connection errors:
```bash
# Check OpenAI API key
echo $OPENAI_API_KEY

# Verify agent manager initialization
python -c "from backend.core.orchestration.agent_manager import AgentManager; print('OK')"
```

### Slow Test Execution

Tests use parallel agent execution but still require API calls:
- Quick test (~5 min): 20 tests × ~15 sec/test
- Full test (~15 min): 44 tests × ~20 sec/test

To speed up:
- Use `--quick` flag
- Reduce `--max-tests` count
- Run tests overnight for full validation

### Understanding Errors

Check the detailed JSON report for:
- Specific error messages per test
- Which factors passed/failed
- Actual vs expected score ranges

## Best Practices

1. **Run Quick Test Before Deployment**: Catches major issues quickly
2. **Full Test Weekly**: Comprehensive validation of scoring changes
3. **Add Tests for Edge Cases**: Found a new scenario? Add a test!
4. **Track Results Over Time**: Save reports to monitor scoring stability
5. **Review Failed Tests**: Each failure reveals potential improvements

## File Locations

- **Test Suite**: `tests/test_score_interview_app_v2.py`
- **Text Report**: `tests/results/score_validation_report.txt`
- **JSON Report**: `tests/results/score_validation_detailed.json`
- **This Documentation**: `tests/README_SCORE_VALIDATION.md`

## Example Test Run

```bash
$ python tests/test_score_interview_app_v2.py --quick

# ... initialization ...

Running test 1/20: excellent_001
  Analyzing answer (751 chars)...
✅ PASS - excellent_001: 8.45 (expected 8.00-9.50)

# ... more tests ...

================================================================================
COMPREHENSIVE SCORE VALIDATION REPORT
Generated: 2025-10-07 11:45:30
================================================================================

SUMMARY: 20 tests, 18 passed (90.0%)
SCORE ACCURACY: avg error 0.28, max error 1.12
SCORE SPREAD: 7.45 points ✅ EXCELLENT differentiation

🎉 Overall system performance: STRONG - Ready for production!

Full report saved to: tests/results/score_validation_report.txt
Detailed results saved to: tests/results/score_validation_detailed.json
```

## Support

For issues or questions about the test suite:
1. Check this README first
2. Review the generated reports
3. Examine `test_score_interview_app_v2.py` test cases
4. Check agent manager and scoring aggregator logs
