# API KEYS USAGE REPORT - OpenRouter & OpenAI

**Generated:** 2025-10-08
**Purpose:** Document all files using OpenRouter and OpenAI API keys

---

## SUMMARY

### API Keys Required:
1. **OPENAI_API_KEY** - OpenAI API key (for Whisper STT and GPT models)
2. **OPENROUTER_API_KEY** - OpenRouter API key (for LLM routing with multiple providers)

### Total Files Using API Keys: **8 core files** + multiple test/script files

---

## 1. CORE LLM CLIENT (PRIMARY API USAGE)

### **File:** `backend/services/llm/client.py`

**Primary Purpose:** Dual-provider LLM client with OpenRouter primary and OpenAI fallback

**API Keys Used:**
- **OPENROUTER_API_KEY** (Line 132)
  - Access: `os.getenv("OPENROUTER_API_KEY")`
  - Usage: Authorization header for OpenRouter API
  - URL: `https://openrouter.ai/api/v1/chat/completions`
  - Models: `openai/gpt-4o-mini`, `openai/gpt-5-nano`

- **OPENAI_API_KEY** (Line 133)
  - Access: `os.getenv("OPENAI_API_KEY")`
  - Usage: Fallback authorization for OpenAI API
  - URL: `https://api.openai.com/v1/chat/completions`
  - Models: `gpt-4o-mini`, `gpt-5-nano`

**Key Validation:**
```python
if not self.openrouter_api_key and not self.openai_api_key:
    raise ValueError(
        "At least one API key must be provided:\n"
        "- OPENROUTER_API_KEY environment variable (primary)\n"
        "- OPENAI_API_KEY environment variable (fallback)"
    )
```

**Authorization Headers:**
- OpenRouter (Line 261): `"Authorization": f"Bearer {self.openrouter_api_key}"`
- OpenAI (Line 307): `"Authorization": f"Bearer {self.openai_api_key}"`

**Failover Logic:**
1. Try OpenRouter first (if key available)
2. On failure, fallback to OpenAI (if key available)
3. Raise error if both fail

---

## 2. SPEECH-TO-TEXT SERVICE

### **File:** `backend/services/audio/stt_service.py`

**Primary Purpose:** Audio transcription using OpenAI Whisper API

**API Keys Used:**
- **OPENAI_API_KEY** (Line 251)
  - Access: `api_key or os.getenv("OPENAI_API_KEY")`
  - Usage: Whisper API authentication
  - URL: `https://api.openai.com/v1/audio/transcriptions`
  - Model: `whisper-1`

**Authorization Header:**
- Line 359: `"Authorization": f"Bearer {self.api_key}"`

**Key Diagnostics:**
- Lines 254-279: Comprehensive API key validation logging
  - Checks key format (should start with "sk-")
  - Validates key length (expected ~50-60 chars)
  - Logs prefix/suffix for verification
  - Warns if key format is incorrect

**Error Handling:**
- Line 422-446: Detailed 401 authentication error logging
  - Shows API key prefix/suffix
  - Lists possible causes (invalid, expired, no credits, wrong key)
  - Provides verification steps

**Fallback:**
- If no API key: Returns fallback message for browser Web Speech API
- Lines 670-679: Fallback transcription mechanism

---

## 3. BACKEND API APPLICATION

### **File:** `backend/api/app.py`

**Primary Purpose:** FastAPI application initialization

**API Keys Used:**
- Indirectly through service initialization
- No direct API key access in this file

**Services Initialized:**
- Line 250-256: AdmitMistakeAgent (uses LLM client → API keys)
- Line 258-266: MindChangeAgent (uses LLM client → API keys)

**Note:** API keys loaded by imported services, not directly in this file

---

## 4. LLM AGENT (FACTOR SCORING)

### **File:** `backend/core/agents/llm_agent.py`

**Primary Purpose:** Base LLM agent for humility factor analysis

**API Keys Used:**
- Indirectly through LLMClient initialization
- Lines 82-88: Creates LLMClient instance (which loads API keys)

**LLM Client Configuration:**
```python
self.llm_client = LLMClient(
    model=model,                    # openai/gpt-4o-mini
    fallback_model=fallback_model,  # gpt-4o-mini
    temperature=temperature,        # 0.4
    max_tokens=max_tokens,          # 1500
    timeout=timeout                 # 45s
)
```

**Note:** Actual API key loading happens in LLMClient class

---

## 5. VALIDATION SCRIPT

### **File:** `scripts/validate_setup.py`

**Primary Purpose:** System setup validation

**API Keys Used:**
- **OPENROUTER_API_KEY** (Line 230)
  - Access: `os.getenv("OPENROUTER_API_KEY")`
  - Usage: Validation check only (not for API calls)
  - Checks if key exists and is not placeholder value

**Validation Logic:**
```python
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    warnings.append("OPENROUTER_API_KEY not set (required for LLM calls)")
elif api_key.startswith("sk-or-v1-your-"):
    warnings.append("OPENROUTER_API_KEY is still set to example value")
```

---

## 6. ENVIRONMENT CONFIGURATION

### **File:** `.env.example`

**Primary Purpose:** Environment variable template

**API Keys Defined:**

1. **OPENAI_API_KEY** (Line 8)
   - Description: OpenAI API key for Whisper STT and GPT models
   - Docs: https://platform.openai.com/api-keys
   - Example value: `your_openai_api_key_here`

2. **OPENROUTER_API_KEY** (Line 14)
   - Description: OpenRouter API key (alternative to OpenAI)
   - Docs: https://openrouter.ai/keys
   - Example value: `sk-or-v1-your-key-here`

**Additional OpenRouter Config:**
- **OPENROUTER_MODEL** (Line 20): Model selection (default: `openai/gpt-4o-mini`)
- **OPENROUTER_BASE_URL** (Line 23): API base URL (default: `https://openrouter.ai/api/v1`)

**LLM Configuration:**
- Lines 40-47: Temperature, max_tokens, timeout, retry attempts

---

## 7. ACTUAL ENVIRONMENT FILE

### **File:** `.env`

**Primary Purpose:** Active environment configuration

**Note:** This file contains actual API keys (not committed to git)

**Security:**
- Should be listed in `.gitignore`
- Never commit this file to version control
- Contains production/development API keys

---

## API KEY LOADING MECHANISM

### Centralized Loading Pattern:

All services use consistent pattern:

```python
# Example from llm/client.py
self.openrouter_api_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY")
self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
```

### .env File Loading:

**Method 1: python-dotenv (most files)**
```python
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent.parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)
```

**Method 2: Direct os.getenv (validation scripts)**
```python
api_key = os.getenv("OPENROUTER_API_KEY")
```

---

## SECURITY BEST PRACTICES

### Current Implementation:

✅ **Good Practices:**
1. API keys loaded from environment variables (not hardcoded)
2. .env.example provided as template
3. Validation checks for key format
4. Error messages show key prefix/suffix only (not full key)
5. Fallback mechanisms if keys unavailable

⚠️ **Areas to Review:**

1. **Logging API Keys:**
   - `stt_service.py` Line 269: Logs partial API key for debugging
   - `stt_service.py` Line 428: Logs key prefix/suffix on errors
   - **Recommendation:** Ensure logs are not exposed in production

2. **Error Messages:**
   - Detailed error messages may expose key format
   - **Recommendation:** Sanitize error messages in production

3. **.env File:**
   - Must be in `.gitignore`
   - **Recommendation:** Verify .gitignore includes `.env`

4. **API Key Rotation:**
   - No automatic rotation mechanism
   - **Recommendation:** Implement key rotation policy

---

## TEST FILES USING API KEYS

### Files in `tests/` Directory:

Based on grep results, the following test files use API keys:

1. **tests/test_api_keys.py**
2. **tests/test_api_keys_diagnosis.py**
3. **tests/test_openrouter_integration.py**
4. **tests/test_openai_gpt4o_mini.py**
5. **tests/test_production_validation.py**
6. **tests/test_stt_service.py**
7. **tests/test_stt_diagnosis.py**

**Usage Pattern:** These files test API functionality, so they require valid API keys to run.

---

## SCRIPTS USING API KEYS

### Files in `scripts/` Directory:

1. **scripts/validate_setup.py** (Line 230)
   - Validates OPENROUTER_API_KEY is set

2. **scripts/test_pipeline.py** (likely uses LLM client)
3. **scripts/run_local.py** (likely initializes services)

---

## FRONTEND FILES USING API KEYS

### Files in `frontend/` Directory:

1. **frontend/gradio_app.py**
2. **frontend/interview_app_enhanced.py**
3. **frontend/interview_app_v2.py**

**Usage:** These files initialize backend services, which load API keys

---

## SUMMARY OF FILES BY API KEY TYPE

### Using OPENROUTER_API_KEY:

**Core Files:**
1. `backend/services/llm/client.py` (Line 132) - Primary LLM client
2. `scripts/validate_setup.py` (Line 230) - Validation only

**Indirect Usage:**
- All files that import `LLMClient` class
- All factor agents (inherit from `LLMAgent`)

### Using OPENAI_API_KEY:

**Core Files:**
1. `backend/services/llm/client.py` (Line 133) - Fallback LLM
2. `backend/services/audio/stt_service.py` (Line 251) - Whisper STT

**Indirect Usage:**
- All files using STT service
- All files using LLM client as fallback

---

## MIGRATION NOTES

### OpenRouter Migration (from docs):

Based on file `OPENROUTER_MIGRATION_COMPLETE.md`:

**Previous:** OpenAI direct API only
**Current:** OpenRouter primary, OpenAI fallback

**Changes Made:**
1. Updated `backend/services/llm/client.py` to support dual providers
2. Updated all agent configs to use OpenRouter models
3. Added OPENROUTER_API_KEY environment variable

**Models Used:**
- Primary: `openai/gpt-4o-mini` (via OpenRouter)
- Reasoning: `openai/gpt-5-nano` (via OpenRouter)
- Fallback: `gpt-4o-mini` (via OpenAI direct)

---

## RECOMMENDATIONS

### Immediate Actions:

1. **Verify .gitignore:**
   ```bash
   grep ".env" .gitignore
   ```

2. **Check API Key Format:**
   - OPENAI_API_KEY should start with `sk-`
   - OPENROUTER_API_KEY should start with `sk-or-v1-`

3. **Test API Keys:**
   ```bash
   python scripts/validate_setup.py
   python tests/test_api_keys.py
   ```

4. **Review Logs:**
   - Check if API keys are being logged anywhere
   - Sanitize logs before sharing

### Long-Term Actions:

1. **Implement Key Rotation:**
   - Schedule regular API key rotation
   - Test rotation process

2. **Add Key Expiry Checks:**
   - Validate keys before use
   - Alert on expiring keys

3. **Secure Production Deployment:**
   - Use secrets management system (AWS Secrets Manager, etc.)
   - Avoid .env files in production

4. **Rate Limiting:**
   - Monitor API usage
   - Implement rate limiting to prevent quota exhaustion

---

## QUICK REFERENCE

### Environment Variables to Set:

```bash
# Required for LLM calls
export OPENROUTER_API_KEY="sk-or-v1-xxxxxxxxxxxxxxxx"

# Required for Whisper STT (and LLM fallback)
export OPENAI_API_KEY="sk-xxxxxxxxxxxxxxxx"

# Optional: Model selection
export OPENROUTER_MODEL="openai/gpt-4o-mini"

# Optional: LLM parameters
export LLM_TEMPERATURE=0.4
export LLM_MAX_TOKENS=1500
export LLM_TIMEOUT=45
```

### Verify Configuration:

```bash
# Check environment variables
env | grep -E "(OPENROUTER|OPENAI)"

# Run validation
python scripts/validate_setup.py

# Test API connectivity
python -c "from backend.services.llm.client import LLMClient; import asyncio; asyncio.run(LLMClient().health_check())"
```

---

## CONTACT & SUPPORT

### Get API Keys:

- **OpenAI:** https://platform.openai.com/api-keys
- **OpenRouter:** https://openrouter.ai/keys

### Documentation:

- **OpenAI Whisper:** https://platform.openai.com/docs/guides/speech-to-text
- **OpenRouter:** https://openrouter.ai/docs

---

**End of Report**
