# 🚀 Quick Start Guide - AHP Humility Assessment

Get up and running in 5 minutes!

---

## ⚡ Step 1: Install Dependencies (2 minutes)

```bash
# Navigate to project directory
cd ahp-humility

# Install Python packages
pip install -r requirements.txt
```

**Expected output**: ~30 packages installed successfully

---

## 🔑 Step 2: Configure API Key (1 minute)

```bash
# Copy environment template
cp .env.example .env

# Edit .env file and add your OpenAI API key
# Replace: OPENAI_API_KEY=sk-your-openai-api-key-here
# With your actual key from: https://platform.openai.com/api-keys
```

**Using nano:**
```bash
nano .env
# Find line: OPENAI_API_KEY=sk-your-openai-api-key-here
# Replace with: OPENAI_API_KEY=sk-proj-your-actual-key
# Save: Ctrl+O, Enter, Ctrl+X
```

**Using vim:**
```bash
vim .env
# Press 'i' for insert mode
# Find and replace the API key line
# Press Esc, type :wq, press Enter
```

---

## ✅ Step 3: Validate Setup (30 seconds)

```bash
python scripts/validate_setup.py
```

**Expected output:**
```
================================================================================
                     1. Checking Directory Structure
================================================================================

✓ Required directories .................................................. [OK]
  All 20 directories found

================================================================================
                          2. Checking Prompt Files
================================================================================

✓ Prompt files .......................................................... [OK]
  All 5 prompt files found

... (more checks) ...

================================================================================
                          VALIDATION SUMMARY
================================================================================

✓ Setup validated successfully!

All systems ready. You can now run:
  • python scripts/run_local.py
  • pytest tests/unit/test_agents/test_admit_mistake.py -v
```

**If you see errors:** Check the error messages and fix before proceeding.

---

## 🧪 Step 4: Run Test Analysis (30 seconds)

```bash
python scripts/run_local.py
```

**What this does:**
- Initializes the agent manager
- Runs analysis on a sample interview transcript
- Displays detailed results with scores, confidence, and evidence

**Expected output:**
```
================================================================================
  AHP HUMILITY ASSESSMENT SYSTEM - LOCAL RUNNER
================================================================================

--------------------------------------------------------------------------------
  INITIALIZATION
--------------------------------------------------------------------------------

🔧 Initializing Agent Manager...
✅ AgentManager initialized with 2 agents
   Available factors: ['admit_mistake', 'mind_change']

--------------------------------------------------------------------------------
  RUNNING ANALYSIS
--------------------------------------------------------------------------------

⚙️  Executing agents in parallel...

✅ Analysis complete in 1250.45 ms
   Received 2 agent responses

--------------------------------------------------------------------------------
  ANALYSIS RESULTS
--------------------------------------------------------------------------------

================================================================================
AGENT #1: admit_mistake_agent
================================================================================

Agent Type: llm
Execution Time: 625.32 ms

--------------------------------------------------------------------------------
FACTOR: ADMIT MISTAKE
--------------------------------------------------------------------------------

📊 Score: 8.50 / 10.0
🎯 Confidence: 0.92 (92%)

💬 Justification:
   Clear acknowledgment of error with full responsibility taken.

📝 Evidence (3 spans):
   [1] (125-144):
   "That was my mistake"

   [2] (250-275):
   "I take full responsibility"

   [3] (300-320):
   "I was wrong to skip"

... (more results) ...

================================================================================
                               SUMMARY
================================================================================

Total Agents Executed: 2
Successful Agents: 2
Total Factor Scores: 2
Total Processing Time: 1250.45 ms

Factor Score Breakdown:
  - admit_mistake: 8.5/10 🟢 Excellent
  - mind_change: 7.8/10 🟢 Excellent
```

---

## 🧪 Step 5: Run Unit Tests (1 minute)

```bash
# Run all AdmitMistake tests
pytest tests/unit/test_agents/test_admit_mistake.py -v -s
```

**Expected output:**
```
========================= test session starts =========================
collected 7 items

tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_admit_mistake_agent_with_clear_admission PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_admit_mistake_agent_with_deflection PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_admit_mistake_agent_with_mixed_signals PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_agent_initialization PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_empty_transcript_handling PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_responsibility_taking_patterns PASSED
tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_denial_patterns PASSED

========================= 7 passed in 2.34s =========================
```

---

## 🎉 You're Ready!

### What You Can Do Now:

1. **Analyze Custom Transcripts**
   - Edit `scripts/run_local.py`
   - Modify the `create_sample_request()` function
   - Add your own interview questions and responses

2. **Adjust Agent Behavior**
   - Edit prompt files in `prompts/factors/`
   - Change scoring weights in `configs/agents/agent_registry.yaml`
   - Modify pattern lists in agent files

3. **Add New Factors**
   - Follow the pattern from `admit_mistake.py` or `mind_change.py`
   - Create new prompts in `prompts/factors/your_factor/`
   - Add to `AgentManager._initialize_agents()`

4. **Explore the Code**
   - Read `README.md` for comprehensive documentation
   - Check `IMPLEMENTATION_SUMMARY.md` for architecture details
   - Review test files for usage examples

---

## 🆘 Troubleshooting

### Problem: `ModuleNotFoundError`
**Solution:**
```bash
# Make sure you're in the project root
cd ahp-humility

# Reinstall dependencies
pip install -r requirements.txt
```

### Problem: `OPENAI_API_KEY not set`
**Solution:**
```bash
# Check if .env file exists
ls -la .env

# If not, copy from example
cp .env.example .env

# Edit and add your key
nano .env
```

### Problem: `Prompt files not found`
**Solution:**
```bash
# Verify prompts exist
ls prompts/system/
ls prompts/factors/admit_mistake/

# Run validation to see what's missing
python scripts/validate_setup.py
```

### Problem: Tests fail
**Solution:**
```bash
# Check validation first
python scripts/validate_setup.py

# Run tests with verbose output
pytest tests/unit/test_agents/test_admit_mistake.py -v -s

# Check the specific error message
```

### Problem: API Rate Limits
**Solution:**
```bash
# Use rule-based only (no API calls) for testing
# Edit scripts/run_local.py or test files
# Set: llm_weight=0.0, rule_weight=1.0
```

---

## 📚 Next Steps

1. **Read the full README**: `README.md`
2. **Check implementation details**: `IMPLEMENTATION_SUMMARY.md`
3. **Explore the code**: Start with `backend/models/schemas.py`
4. **Run with your data**: Modify `scripts/run_local.py`
5. **Add new factors**: Follow existing patterns

---

## 💡 Useful Commands

```bash
# Validate entire setup
python scripts/validate_setup.py

# Run analysis
python scripts/run_local.py

# Health check only
python scripts/run_local.py health

# Run all tests
pytest tests/unit/test_agents/ -v

# Run specific test
pytest tests/unit/test_agents/test_admit_mistake.py::TestAdmitMistakeAgent::test_admit_mistake_agent_with_clear_admission -v

# Run tests with coverage
pytest tests/unit/test_agents/ --cov=backend -v

# Format code
black backend/ tests/

# Type checking
mypy backend/
```

---

## 🎯 Quick Example - Custom Analysis

Create a new file `my_analysis.py`:

```python
import asyncio
from backend.core.orchestration.agent_manager import AgentManager
from backend.models.schemas import (
    AnalysisRequest,
    InterviewQuestion,
    TranscriptSegment,
    FactorName
)

async def analyze_my_interview():
    # Create your question
    question = InterviewQuestion(
        question_id="custom_q1",
        question_text="Tell me about a time you changed your mind.",
        factors_targeted=[FactorName.MIND_CHANGE]
    )

    # Create your transcript
    transcript = [
        TranscriptSegment(
            speaker="candidate",
            text="Initially, I was against remote work. But after trying it, I completely changed my perspective."
        )
    ]

    # Create request
    request = AnalysisRequest(
        session_id="my_session",
        question=question,
        transcript=transcript,
        factors_to_analyze=[FactorName.MIND_CHANGE]
    )

    # Analyze
    manager = AgentManager()
    responses = await manager.analyze(request)

    # Print results
    for response in responses:
        for score in response.factor_scores:
            print(f"Factor: {score.factor_name.value}")
            print(f"Score: {score.score:.2f}/10")
            print(f"Justification: {score.justification}")

# Run it
asyncio.run(analyze_my_interview())
```

Run it:
```bash
python my_analysis.py
```

---

## ✅ Success Checklist

- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] API key configured in `.env`
- [ ] Validation passes (`python scripts/validate_setup.py`)
- [ ] Test analysis runs (`python scripts/run_local.py`)
- [ ] Tests pass (`pytest tests/unit/test_agents/ -v`)

**All checked?** 🎉 You're ready to use the AHP Humility Assessment System!

---

## 📞 Need Help?

- Check `README.md` for detailed documentation
- Review `IMPLEMENTATION_SUMMARY.md` for architecture
- Look at test files for usage examples
- Check error messages from `validate_setup.py`

**Happy analyzing! 🚀**
