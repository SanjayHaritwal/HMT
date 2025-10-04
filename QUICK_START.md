# Quick Start Guide

## Test the System (30 seconds)

```bash
python scripts/test_basic_pipeline.py
```

**Expected:** `🎉 ALL TESTS PASSED - System is working correctly!`

---

## Run Analysis on Sample Text

```bash
python -c "
import asyncio
from backend.core.orchestration.agent_manager import AgentManager

async def analyze():
    manager = AgentManager(enable_caching=False)
    results = await manager.analyze_all(
        'Tell me about a mistake you made',
        'I made a mistake last year and took full responsibility. I learned from it and improved my process.'
    )
    
    print('\nResults:')
    for agent, result in results.items():
        print(f'{agent:20s}: {result[\"score\"]:.1f}/10')

asyncio.run(analyze())
"
```

---

## File Locations

### Test Scripts
- `scripts/test_basic_pipeline.py` - Main test (start here!)
- `scripts/test_integration.py` - Full integration test
- `scripts/test_gradio_minimal.py` - Minimal UI test

### Agent Prompts
- `backend/core/prompts/factors/{factor_name}/system.txt`
- `backend/core/prompts/factors/{factor_name}/task.txt`

### Documentation
- `README.md` - Main docs
- `FINAL_STATUS.md` - Current status
- `FIXES_SUMMARY.md` - Recent fixes

---

## Environment Variables

```bash
# Required for LLM analysis
export OPENROUTER_API_KEY="your_key"

# Optional for text-to-speech
export ELEVEN_API_KEY="your_key"
```

---

## Common Commands

```bash
# Test everything
python scripts/test_basic_pipeline.py

# Test individual agents
python -c "from backend.core.orchestration.agent_manager import AgentManager; import asyncio; m = AgentManager(); print(asyncio.run(m.analyze_all('question', 'answer')))"

# Run Gradio UI
python scripts/test_gradio_minimal.py

# Full app
python frontend/gradio_app.py
```

---

## Troubleshooting

**Problem:** Agents return errors
**Solution:** Check `OPENROUTER_API_KEY` is set

**Problem:** No prompts loaded (system=0 chars)
**Solution:** Run `ls backend/core/prompts/factors/` to verify files exist

**Problem:** Test fails
**Solution:** Run with verbose output: `python scripts/test_basic_pipeline.py 2>&1 | less`

---

## Quick Test Output

```
============================================================
STEP 1: Component Isolation Tests
============================================================
✓ Agent Manager initialized with 10 agents
✓ Scoring Aggregator initialized
✓ Session created
✓ Report Generator initialized
✓ 10/10 agents have prompts loaded

============================================================
STEP 2: Agent Analysis Test
============================================================
✓ Analysis complete: 10 agents returned results

============================================================
STEP 3: Score Aggregation Test
============================================================
✓ Aggregation complete
Overall Humility Score: 5.72/10

============================================================
STEP 4: Report Generation Test
============================================================
✓ Session created
✓ Report generated
✓ Report file size: 45.2 KB

🎉 ALL TESTS PASSED - System is working correctly!
```

---

**Start here:** `python scripts/test_basic_pipeline.py`
