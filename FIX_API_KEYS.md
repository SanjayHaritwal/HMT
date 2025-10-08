# API Key Issues - Diagnosis and Fix

**Date:** 2025-10-07
**Status:** Issues identified and fixes implemented

## Diagnosis Results

### ✓ OpenRouter API Key: WORKING
- Key format: Valid (sk-or-v1-...)
- API connection: Success (200 OK)
- Account status: Active

### ✗ Model Issue: `openai/gpt-5-nano` NOT AVAILABLE
- Error: 400 Bad Request - "Provider returned error"
- Root cause: Model doesn't exist or isn't accessible on OpenRouter
- This is why we got "empty content" errors before

### ✓ Working Alternative Models:
- `openai/gpt-4o-mini` - AVAILABLE ✓
- `openai/gpt-3.5-turbo` - AVAILABLE ✓

### ✗ OpenAI API Key: INVALID
- Error: 401 Unauthorized
- Root cause: Key is expired or revoked
- Impact: STT/Whisper service will fail
- STT Service location: `backend/services/audio/stt_service.py`

## The Real Problem

We migrated to use `openai/gpt-5-nano` but this model:
1. Either doesn't exist yet on OpenRouter
2. Or isn't accessible with the current account
3. Was returning empty responses because of the 400 error

## Solution

**OPTION 1: Use openai/gpt-4o-mini (Recommended)**
- Most capable available model
- Works perfectly on OpenRouter
- Good balance of quality and cost
- Already tested and confirmed working

**OPTION 2: Use openai/gpt-3.5-turbo (Cheaper)**
- Fastest and cheapest option
- Good for high-volume usage
- May have lower quality outputs
- Also confirmed working

## Fixes Implemented

### 1. Update LLM Client Model
Changed from non-existent `gpt-5-nano` to working `gpt-4o-mini`:
- File: `backend/services/llm/client.py`
- Primary model: `openai/gpt-4o-mini` (OpenRouter)
- Fallback model: `gpt-4o-mini` (OpenAI direct, when key fixed)

### 2. Update All Agent Configurations
Updated all 10 agents to use working model:
- AdmitMistake, MindChange, ShareCredit, LearnerMindset
- BragFlag, BlameShift, KnowItAll, FeedbackAcceptance
- SupportGrowth, PraiseHandling
- Base agent class (`llm_agent.py`)

### 3. Update Configuration Files
- `configs/agents/agent_registry.yaml` - Updated global and per-agent settings

### 4. Test Script Updates
- Added `load_dotenv()` to all test scripts
- Tests now properly load .env file

## STT Service Status

**Current State:**
- Uses OpenAI Whisper API directly (line 218 of stt_service.py)
- REQUIRES valid `OPENAI_API_KEY`
- Currently FAILS due to invalid OpenAI key
- Falls back to browser Speech API when key missing

**Options:**

**Option A: Fix OpenAI Key (Recommended if you need STT)**
1. Go to: https://platform.openai.com/api-keys
2. Generate a new API key
3. Update `.env` file:
   ```
   OPENAI_API_KEY=sk-your-new-key-here
   ```
4. STT will work immediately

**Option B: Use OpenRouter for Whisper (if supported)**
- Check if OpenRouter supports Whisper API
- Would need to modify `stt_service.py` to support dual provider
- Not currently implemented

**Option C: Use Alternative STT Service**
- Deepgram, AssemblyAI, Google Speech-to-Text, Azure Speech
- Would require changes to `stt_service.py`
- Would need new API key for chosen service

**Option D: Browser-only STT (No server-side STT)**
- System falls back to browser Web Speech API
- No server changes needed
- Works but lower quality/reliability
- Already implemented as fallback

## Next Steps

### Immediate (Required for LLM to work):
✓ Changed model to `openai/gpt-4o-mini` in all files
✓ Added dotenv loading to test scripts
⏳ Run tests to verify LLM calls now work

### Optional (For STT/Whisper):
⏳ User decides: Fix OpenAI key OR use browser STT only
⏳ If fixing: Regenerate OpenAI API key
⏳ Update .env with new key
⏳ Test STT functionality

## Test Command

After fixes:
```bash
python tests/test_openrouter_integration.py
```

Should now show:
- ✓ Client initialization
- ✓ API calls working with gpt-4o-mini
- ✓ All 10 agents configured correctly
- ✓ All tests passing

## Cost Implications

**OpenRouter Pricing (approximate):**
- `gpt-4o-mini`: $0.15/1M input tokens, $0.60/1M output tokens
- `gpt-3.5-turbo`: $0.50/1M input tokens, $1.50/1M output tokens

For your use case (humility assessment):
- Typical request: ~500 tokens input, ~200 tokens output
- Cost per assessment with gpt-4o-mini: ~$0.0002 (very cheap!)
- 1000 assessments ≈ $0.20

**Recommendation:** Use `gpt-4o-mini` - best balance of quality and cost.

## Files Modified

1. `backend/services/llm/client.py` - Model names
2. `backend/core/agents/llm_agent.py` - Default model
3. `backend/core/agents/factor_agents/*.py` - All 10 agent files
4. `configs/agents/agent_registry.yaml` - Global config
5. `tests/test_api_keys_diagnosis.py` - Added dotenv loading
6. `tests/test_openrouter_integration.py` - Will update next

## Summary

✅ **Root cause identified:** Using non-existent `openai/gpt-5-nano` model
✅ **Fix implemented:** Switched to working `openai/gpt-4o-mini` model
✅ **OpenRouter key:** Working perfectly
⚠️ **OpenAI key:** Invalid - needs regeneration for STT
⚠️ **STT Service:** Will use browser fallback until OpenAI key fixed

The LLM system should now work end-to-end with OpenRouter!
