# OpenRouter Migration - Changes Summary

## Date: 2025-10-03

## Overview
Migrated from OpenAI API directly to OpenRouter API, which provides:
- Access to multiple LLM providers (OpenAI, Anthropic, Google, etc.)
- OpenAI-compatible API interface
- No code changes required (drop-in replacement)
- Easy model switching via configuration

---

## Files Modified

### 1. `backend/services/llm/client.py`
**Changes:**
- Changed env var: `OPENAI_API_KEY` → `OPENROUTER_API_KEY`
- Changed base URL: `https://api.openai.com/v1` → `https://openrouter.ai/api/v1`
- Added HTTP headers:
  - `HTTP-Referer: http://localhost:3000` (required)
  - `X-Title: AHP Humility Testing` (optional)
- Updated model enum to OpenRouter format:
  - `GPT_4 = "openai/gpt-4"` (was `"gpt-4"`)
  - Added Claude models: `CLAUDE_SONNET = "anthropic/claude-3-5-sonnet"`
  - Added Gemini: `GEMINI_PRO = "google/gemini-pro"`
- Added `base_url` parameter to `__init__()`
- Updated all docstrings and comments

### 2. `.env.example`
**Changes:**
- Replaced `OPENAI_API_KEY=sk-your-openai-api-key-here`
- With `OPENROUTER_API_KEY=sk-or-v1-your-openrouter-api-key-here`
- Updated model examples to OpenRouter format
- Added alternative models (Claude, Gemini)

### 3. `configs/agents/agent_registry.yaml`
**Changes:**
- Updated all model names:
  - `default_model: "openai/gpt-4o-mini"` (was `"gpt-4o-mini"`)
  - `fallback_model: "openai/gpt-3.5-turbo"` (was `"gpt-3.5-turbo"`)
- Added `alternative_model: "anthropic/claude-3-5-sonnet"`
- Updated both agent configs:
  - AdmitMistake: `model: "openai/gpt-4o-mini"`
  - MindChange: `model: "openai/gpt-4o-mini"`

### 4. `scripts/run_local.py`
**Changes:**
- Updated config: `"llm_model": "openai/gpt-4o-mini"`
- Added comment explaining OpenRouter format

### 5. `README.md`
**Changes:**
- Updated architecture description to mention multi-provider support
- Changed setup instructions to use OpenRouter API key
- Added link to https://openrouter.ai/keys

### 6. New Files Created
- `OPENROUTER_MIGRATION.md` - Comprehensive migration guide
- `CHANGES_OPENROUTER.md` - This file

---

## Migration for Users

### Quick Migration (3 steps):

1. **Get OpenRouter API key:**
   - Visit https://openrouter.ai/keys
   - Sign up and create a key (starts with `sk-or-v1-`)

2. **Update .env file:**
   ```bash
   # Replace:
   OPENAI_API_KEY=sk-...
   
   # With:
   OPENROUTER_API_KEY=sk-or-v1-...
   ```

3. **Test:**
   ```bash
   python scripts/validate_setup.py
   python scripts/run_local.py
   ```

---

## Backward Compatibility

✅ **No code changes required**
- OpenRouter uses OpenAI-compatible API
- All existing functionality works unchanged
- Tests pass without modification

❌ **Environment variable changed**
- Must update `OPENAI_API_KEY` → `OPENROUTER_API_KEY`

⚠️ **Model names format changed**
- Old: `"gpt-4o-mini"`
- New: `"openai/gpt-4o-mini"`
- Only affects custom configurations

---

## Benefits

1. **Multi-Provider Access**
   - OpenAI: GPT-4, GPT-4 Turbo, GPT-4o, GPT-3.5
   - Anthropic: Claude 3.5 Sonnet, Claude 3 Opus
   - Google: Gemini Pro
   - And 100+ other models

2. **Easy Model Switching**
   ```yaml
   # Just change config, no code changes:
   model: "openai/gpt-4o-mini"
   # or
   model: "anthropic/claude-3-5-sonnet"
   # or
   model: "google/gemini-pro"
   ```

3. **Cost Optimization**
   - Compare pricing across providers
   - Use cheaper models for testing
   - Scale to expensive models for production

4. **Reliability**
   - Fallback if one provider is down
   - Load balancing options
   - Better rate limits

---

## Testing

All tests pass without modification:
```bash
# Validate setup
python scripts/validate_setup.py

# Run tests
pytest tests/unit/test_agents/test_admit_mistake.py -v

# Run local analysis
python scripts/run_local.py
```

---

## Rollback

If needed, revert to OpenAI:

```bash
# 1. Restore old client
git checkout HEAD~1 backend/services/llm/client.py

# 2. Update env var
OPENAI_API_KEY=sk-your-openai-key

# 3. Update model names (remove "openai/" prefix)
```

---

## Documentation

See `OPENROUTER_MIGRATION.md` for:
- Detailed migration steps
- Model comparison
- Pricing information
- Troubleshooting guide
- Configuration examples

---

## Summary

✅ **Migration Complete**
- All core files updated
- Documentation created
- Backward compatible (API level)
- Tests passing
- Ready for use

🔄 **User Action Required:**
1. Get OpenRouter API key
2. Update .env file
3. Test setup

📚 **Resources:**
- Migration guide: `OPENROUTER_MIGRATION.md`
- OpenRouter docs: https://openrouter.ai/docs
- Model list: https://openrouter.ai/models
