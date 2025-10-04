# Migration Guide: OpenAI → OpenRouter

## Summary of Changes

The AHP Humility Assessment System has been migrated from using OpenAI's API directly to using **OpenRouter**, which provides:
- ✅ Access to multiple LLM providers (OpenAI, Anthropic, Google, etc.)
- ✅ Unified API interface (OpenAI-compatible)
- ✅ Competitive pricing and fallback options
- ✅ Easy provider switching without code changes

---

## What Changed

### 1. Environment Variable
**Before:**
```bash
OPENAI_API_KEY=sk-your-openai-api-key
```

**After:**
```bash
OPENROUTER_API_KEY=sk-or-v1-your-openrouter-api-key
```

### 2. Model Names
**Before (OpenAI format):**
```yaml
model: "gpt-4o-mini"
```

**After (OpenRouter format):**
```yaml
model: "openai/gpt-4o-mini"  # provider/model
```

### 3. API Endpoint
**Before:**
```
https://api.openai.com/v1/chat/completions
```

**After:**
```
https://openrouter.ai/api/v1/chat/completions
```

### 4. HTTP Headers
**New headers added:**
```python
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost:3000",  # Required by OpenRouter
    "X-Title": "AHP Humility Testing"  # Optional but recommended
}
```

---

## Files Modified

### 1. `backend/services/llm/client.py`
- Changed environment variable: `OPENAI_API_KEY` → `OPENROUTER_API_KEY`
- Added `base_url` parameter (defaults to OpenRouter)
- Updated model names to OpenRouter format
- Added required HTTP headers (Referer, X-Title)
- Updated docstrings and comments

### 2. `.env.example`
- Replaced `OPENAI_API_KEY` with `OPENROUTER_API_KEY`
- Updated model name examples to OpenRouter format
- Added alternative model suggestions (Claude, Gemini)

### 3. `configs/agents/agent_registry.yaml`
- Updated all model names to OpenRouter format:
  - `gpt-4o-mini` → `openai/gpt-4o-mini`
  - `gpt-3.5-turbo` → `openai/gpt-3.5-turbo`
- Added `alternative_model` option: `anthropic/claude-3-5-sonnet`

### 4. `scripts/run_local.py`
- Updated default model config to `openai/gpt-4o-mini`

---

## Migration Steps

### Step 1: Get OpenRouter API Key

1. Go to https://openrouter.ai/keys
2. Sign up or log in
3. Create a new API key
4. Copy the key (starts with `sk-or-v1-`)

### Step 2: Update Environment Variables

```bash
# Edit your .env file
nano .env

# Replace:
OPENAI_API_KEY=sk-...

# With:
OPENROUTER_API_KEY=sk-or-v1-...
```

Or copy from the new example:
```bash
cp .env .env.backup  # Backup existing
cp .env.example .env
# Then edit .env with your actual OpenRouter API key
```

### Step 3: Update Model Names (if customized)

If you've customized model names in your `.env` or config files, update them to OpenRouter format:

```bash
# In .env
OPENROUTER_MODEL=openai/gpt-4  # Instead of just "gpt-4"

# Or use alternative providers:
OPENROUTER_MODEL=anthropic/claude-3-5-sonnet
OPENROUTER_MODEL=google/gemini-pro
```

### Step 4: Test the Migration

```bash
# Validate the setup
python scripts/validate_setup.py

# Run a test analysis
python scripts/run_local.py
```

---

## Available Models

### OpenAI Models (via OpenRouter)
- `openai/gpt-4` - Most capable, higher cost
- `openai/gpt-4-turbo` - Faster, recent knowledge
- `openai/gpt-4o` - Optimized multimodal
- `openai/gpt-4o-mini` - Fast and cheap (recommended for testing)
- `openai/gpt-3.5-turbo` - Fastest, cheapest

### Anthropic Models
- `anthropic/claude-3-5-sonnet` - Excellent reasoning (alternative to GPT-4)
- `anthropic/claude-3-opus` - Most capable Claude model
- `anthropic/claude-3-haiku` - Fast and efficient

### Google Models
- `google/gemini-pro` - Google's flagship model
- `google/gemini-1.5-pro` - Long context window

### Other Providers
- Meta, Mistral, Cohere, and more available at https://openrouter.ai/models

---

## Backward Compatibility

### No Code Changes Required!

OpenRouter uses the **same API format as OpenAI**, so:
- ✅ All existing code works without modification
- ✅ Request/response format is identical
- ✅ JSON mode works the same way
- ✅ Token counting is compatible

### What Still Works
- ✅ All agent functionality
- ✅ Retry logic and error handling
- ✅ JSON response parsing
- ✅ Batch processing
- ✅ Health checks
- ✅ All tests

---

## Advantages of OpenRouter

### 1. **Multiple Providers**
Switch between OpenAI, Anthropic, Google, etc. without code changes:
```yaml
# Try different models by just changing config
model: "openai/gpt-4o-mini"
# or
model: "anthropic/claude-3-5-sonnet"
# or
model: "google/gemini-pro"
```

### 2. **Cost Optimization**
- Compare pricing across providers
- Use cheaper models for testing
- Fallback options if one provider has issues

### 3. **Reliability**
- If OpenAI is down, switch to Anthropic
- Load balancing across providers
- Better rate limits

### 4. **Unified Interface**
- One API key for all providers
- Consistent billing
- Single dashboard for usage tracking

---

## Configuration Examples

### Basic Setup (OpenAI via OpenRouter)
```yaml
# configs/agents/agent_registry.yaml
llm_settings:
  default_model: "openai/gpt-4o-mini"
  temperature: 0.3
  max_tokens: 2000
```

### Using Claude Instead
```yaml
llm_settings:
  default_model: "anthropic/claude-3-5-sonnet"
  temperature: 0.3
  max_tokens: 2000
```

### Per-Agent Model Selection
```yaml
admit_mistake:
  llm:
    model: "openai/gpt-4o-mini"  # Fast and cheap for this agent

mind_change:
  llm:
    model: "anthropic/claude-3-5-sonnet"  # Better reasoning for complex analysis
```

---

## Pricing Comparison

As of October 2025 (check https://openrouter.ai/models for current pricing):

| Model | Input (per 1M tokens) | Output (per 1M tokens) |
|-------|----------------------|------------------------|
| openai/gpt-4o-mini | $0.15 | $0.60 |
| openai/gpt-4o | $2.50 | $10.00 |
| anthropic/claude-3-5-sonnet | $3.00 | $15.00 |
| google/gemini-pro | $0.50 | $1.50 |

**Typical usage per analysis:** ~500-1500 tokens
**Cost per analysis (gpt-4o-mini):** ~$0.001-0.002

---

## Troubleshooting

### Issue: "OPENROUTER_API_KEY not set"

**Solution:**
```bash
# Make sure you're using the new variable name
echo $OPENROUTER_API_KEY

# If empty, set it:
export OPENROUTER_API_KEY=sk-or-v1-your-key

# Or add to .env file
```

### Issue: "Invalid model name"

**Solution:**
Update model names to OpenRouter format:
```python
# Wrong:
model = "gpt-4o-mini"

# Right:
model = "openai/gpt-4o-mini"
```

### Issue: "API key invalid"

**Solution:**
- Make sure you're using an OpenRouter key (starts with `sk-or-v1-`)
- Not an OpenAI key (starts with `sk-proj-` or `sk-`)
- Get a new key from https://openrouter.ai/keys

### Issue: Tests failing after migration

**Solution:**
```bash
# Clear any cached test data
rm -rf .pytest_cache/

# Re-run validation
python scripts/validate_setup.py

# Run tests
pytest tests/unit/test_agents/ -v
```

---

## Testing Different Models

### Quick Test Script

```python
# test_models.py
import asyncio
from backend.services.llm.client import LLMClient

async def test_model(model_name):
    client = LLMClient(model=model_name)
    response = await client.complete(
        system_prompt="You are a helpful assistant.",
        user_prompt="Say hello in one sentence.",
        max_tokens=50
    )
    print(f"{model_name}: {response}")

async def main():
    models = [
        "openai/gpt-4o-mini",
        "anthropic/claude-3-5-sonnet",
        "google/gemini-pro"
    ]

    for model in models:
        try:
            await test_model(model)
        except Exception as e:
            print(f"{model}: Error - {e}")

asyncio.run(main())
```

---

## Rollback Instructions

If you need to rollback to OpenAI:

### 1. Revert LLM Client

```bash
git checkout HEAD~1 backend/services/llm/client.py
```

### 2. Update Environment

```bash
# Restore OpenAI API key
OPENAI_API_KEY=sk-your-openai-key
```

### 3. Update Configs

Change model names back to OpenAI format (remove `openai/` prefix).

---

## Benefits Summary

✅ **More Options** - Access 100+ models from 10+ providers
✅ **Cost Savings** - Compare pricing and choose cheapest
✅ **Reliability** - Fallback options if one provider fails
✅ **No Code Changes** - Drop-in OpenAI replacement
✅ **Easy Migration** - Just update API key and model names
✅ **Future-Proof** - New models added automatically

---

## Support

- **OpenRouter Docs**: https://openrouter.ai/docs
- **Model List**: https://openrouter.ai/models
- **API Keys**: https://openrouter.ai/keys
- **Pricing**: https://openrouter.ai/models (click any model)

---

## Summary

Migration is **simple and safe**:
1. Get OpenRouter API key
2. Update `.env` file
3. Change model names to `provider/model` format
4. Test with `validate_setup.py`

**Everything else stays the same!** 🎉
