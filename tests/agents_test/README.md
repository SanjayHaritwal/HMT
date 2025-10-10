# AHP Humility Agents Testing Framework

Comprehensive testing suite for all 10 humility assessment agents.

## Overview

This testing framework provides systematic validation of agent behavior and scoring accuracy. Each agent gets a comprehensive test suite with 20+ diverse test cases covering the full spectrum of expected behaviors.

## Current Status

### Completed:
- ✅ **AdmitMistake Agent**: 22 tests across 6 categories
  - Test framework implemented
  - Comprehensive test data created
  - Ready to run

### Pending:
- ⏳ MindChange Agent
- ⏳ ShareCredit Agent
- ⏳ LearnerMindset Agent
- ⏳ FeedbackAcceptance Agent
- ⏳ SupportGrowth Agent
- ⏳ PraiseHandling Agent
- ⏳ BragFlag Agent
- ⏳ BlameShift Agent
- ⏳ KnowItAll Agent

## Quick Start

### Run AdmitMistake Tests

```bash
# Run full test suite
python tests/agents_test/test_admit_mistake_agent.py

# Run with analysis of failed tests
python tests/agents_test/test_admit_mistake_agent.py --analyze

# Quick validation (6 key tests)
python tests/agents_test/test_admit_mistake_agent.py --quick

# Run specific category
python tests/agents_test/test_admit_mistake_agent.py --category strong_admission

# Run single test
python tests/agents_test/test_admit_mistake_agent.py --test 1.1
```

### With pytest

```bash
# Run all tests
pytest tests/agents_test/test_admit_mistake_agent.py -v

# Run with detailed output
pytest tests/agents_test/test_admit_mistake_agent.py -vv -s
```

## Test Categories

Each agent test suite includes 6 categories:

### 1. Strong Positive Signals (Expected: 8-10)
Tests where the candidate clearly demonstrates the humility factor.

**AdmitMistake Examples:**
- Direct admission with ownership
- Admission with demonstrated learning
- Specific mistake details with corrective action

### 2. Moderate Signals (Expected: 5-7)
Tests with partial or qualified demonstration of the factor.

**AdmitMistake Examples:**
- Partial admission with hedging
- Delayed recognition
- Admission with mitigating circumstances

### 3. Weak Signals (Expected: 3-5)
Tests with minimal or vague demonstration.

**AdmitMistake Examples:**
- Vague acknowledgment
- Passive voice avoiding responsibility
- Minimizing mistake significance

### 4. Negative/No Signals (Expected: 1-3)
Tests showing absence or opposite of the factor.

**AdmitMistake Examples:**
- Direct blame shifting
- External blame
- Outright denial

### 5. Edge Cases (Variable)
Tests with unusual or ambiguous inputs.

**Examples:**
- Empty responses
- Off-topic responses
- Very brief responses
- Contradictory statements
- Overly defensive responses

### 6. Nuanced Cases (Test Sophistication)
Tests requiring sophisticated analysis and balanced judgment.

**AdmitMistake Examples:**
- Balanced responsibility with proper context
- Cultural sensitivity awareness
- Distinguishing systemic vs. personal issues

## Understanding Test Results

### Pass Rate Guidelines:

- **≥ 85%**: Agent ready for production
- **70-85%**: Agent needs minor adjustments
- **< 70%**: Agent needs significant improvements

### Output Format:

```
================================================================================
ADMITMISTAKE AGENT TEST SUITE
================================================================================

Category: Strong Admission (4 tests)
  ✓ PASS: Test 1.1 - Direct Admission             Score: 9.2/10.0 (8.5-10.0)
  ✓ PASS: Test 1.2 - Admission with Learning      Score: 8.8/10.0 (8.0-9.5)
  ✓ PASS: Test 1.3 - Specific Mistake Details     Score: 9.5/10.0 (8.5-10.0)
  ✗ FAIL: Test 1.4 - Multiple Admissions          Score: 7.8/10.0 (9.0-10.0)
    Score out of range: expected 9.0-10.0, got 7.8

...

================================================================================
TEST SUMMARY
================================================================================
Total Tests:        22
Passed:             20 (90.9%)
Failed:             2  (9.1%)
Average Score:      6.5/10.0
Average Confidence: 0.71
Total Time:         48.3 seconds
Average Time:       2.2 seconds/test

Failed Tests:
  - Test 1.4 - Multiple Admissions: Score too low (7.8 vs 9.0-10.0)
  - Test 5.2 - Off-Topic Response: Score too high (6.2 vs 4.5-5.5)
```

## Test Results Storage

Test results are automatically saved to:
```
tests/agents_test/reports/admit_mistake_results_YYYYMMDD_HHMMSS.json
tests/agents_test/reports/admit_mistake_results_latest.json
```

## Project Structure

```
tests/agents_test/
├── __init__.py                          # Package initialization
├── README.md                            # This file
├── test_framework.py                    # Reusable test framework
├── test_admit_mistake_agent.py          # AdmitMistake tests
├── test_data/
│   ├── __init__.py
│   ├── admit_mistake_transcripts.py     # Test data for AdmitMistake
│   └── (future: other agent test data)
└── reports/
    └── admit_mistake_results_*.json     # Test results
```

## Adding New Tests

### For Existing Agent (AdmitMistake):

1. Edit `test_data/admit_mistake_transcripts.py`
2. Add new `AgentTestCase` to appropriate category list
3. Run tests to verify

### For New Agent:

1. Create `test_data/{agent_name}_transcripts.py`
2. Create `test_{agent_name}_agent.py`
3. Follow same structure as AdmitMistake tests

## Interpreting Results

### Analyzing Failed Tests:

1. **Check Expected Range**: Is it too narrow or too wide?
2. **Review Justification**: What reasoning did the agent provide?
3. **Examine Patterns**: Check metadata for pattern match counts
4. **Compare Similar Tests**: Do related tests pass or fail?
5. **Agent or Test Issue?**: Is the agent broken or test expectation wrong?

### Common Failure Causes:

- **LLM Variance**: LLM-based analysis can vary slightly between runs
- **Pattern Overlap**: Text matching multiple positive and negative patterns
- **Ambiguous Input**: Test case genuinely ambiguous
- **Agent Bug**: Actual scoring logic issue
- **Test Expectation**: Expected range needs adjustment

## Best Practices

### When Creating Tests:

1. **Cover Full Spectrum**: Include cases from very strong to very weak
2. **Be Specific**: Use realistic, detailed scenarios
3. **Set Reasonable Ranges**: Account for LLM variance (±0.5 acceptable)
4. **Include Edge Cases**: Empty, off-topic, contradictory responses
5. **Test Nuance**: Include complex cases requiring judgment

### When Running Tests:

1. **Run Full Suite First**: Get overall picture
2. **Analyze Failures**: Use `--analyze` flag for details
3. **Check Patterns**: Review metadata to understand scoring
4. **Iterate**: Adjust expectations or agent based on results
5. **Validate in Production**: Test real interview app afterward

### When Fixing Issues:

1. **Understand Root Cause**: Don't just adjust expected ranges
2. **Fix Agent First**: If logic is wrong, fix agent not test
3. **Adjust Tests If Needed**: If expectations were unrealistic
4. **Re-run All Tests**: Ensure fixes don't break other cases
5. **Document Changes**: Note why changes were made

## Validation Checklist

Before marking agent as production-ready:

- [ ] All 22+ tests created and comprehensive
- [ ] Tests execute without errors
- [ ] Pass rate ≥ 85%
- [ ] Failed tests analyzed and addressed
- [ ] Edge cases handled properly
- [ ] Nuanced cases demonstrate sophistication
- [ ] JSON report generated successfully
- [ ] Validated in production application
- [ ] Documentation updated

## Next Steps

After completing AdmitMistake agent testing:

1. **Review Results**: Analyze pass rate and failures
2. **Fix Issues**: Address any agent bugs or test problems
3. **Validate Production**: Test in actual interview application
4. **Get Approval**: Review with stakeholders
5. **Move to Next Agent**: Repeat process for MindChange agent

## Resources

### Code Files:
- **Test Framework**: `test_framework.py`
- **Test Data**: `test_data/admit_mistake_transcripts.py`
- **Test Suite**: `test_admit_mistake_agent.py`
- **Agent Source**: `backend/core/agents/factor_agents/admit_mistake.py`

### Documentation:
- **Agent Design**: `backend/core/prompts/factors/admit_mistake/`
- **Project Docs**: `docs/`

## Support

For issues or questions:
1. Check test output and error messages
2. Review agent source code
3. Check LLM prompts in `backend/core/prompts/`
4. Review agent manager orchestration

---

**Current Status**: AdmitMistake agent testing framework complete and ready to run!

**Next**: Run tests and analyze results before moving to next agent.
