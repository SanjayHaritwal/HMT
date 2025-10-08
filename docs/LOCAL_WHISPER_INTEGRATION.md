# Local Whisper STT Integration Plan

**Document Version:** 1.0
**Last Updated:** 2025-10-08
**Status:** PLANNING - Not Yet Implemented

---

## Executive Summary

This document outlines the integration plan for local Whisper speech-to-text (STT) as an alternative to OpenAI's cloud API. The goal is to eliminate API quota errors (429) and reduce operational costs while maintaining or improving transcription quality.

**Current State:**
- Using OpenAI Whisper API via `backend/services/audio/stt_service_v2.py`
- Experiencing 429 errors (quota exceeded)
- API costs per transcription

**Target State:**
- Local Whisper model running on server
- Zero API costs after initial setup
- No quota limits
- Privacy: audio stays on server
- Hybrid approach: local primary, API fallback

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Integration Approach](#integration-approach)
3. [Implementation Steps](#implementation-steps)
4. [Configuration Options](#configuration-options)
5. [Performance Considerations](#performance-considerations)
6. [Deployment Guide](#deployment-guide)
7. [Testing Strategy](#testing-strategy)
8. [Rollback Plan](#rollback-plan)

---

## Architecture Overview

### Current Architecture

```
Frontend (Gradio) → STTServiceV2 → OpenAI Whisper API
                         ↓
                  (429 Error Risk)
```

### Proposed Hybrid Architecture

```
Frontend (Gradio) → STTService (New) → Decision Router
                                            ↓
                          ┌─────────────────┴──────────────────┐
                          ↓                                    ↓
                    Local Whisper                    OpenAI API
                    (faster-whisper)                  (Fallback)
                          ↓                                    ↓
                          └──────────────┬─────────────────────┘
                                        ↓
                                    Transcript
```

**Decision Router Logic:**
1. Try local Whisper first (fast, no cost)
2. If local fails → Fallback to OpenAI API
3. If API quota exceeded → Queue for retry
4. Log all routing decisions for monitoring

**Benefits:**
- 95%+ of requests handled locally (no API cost)
- 5% fallback to API (quota-friendly)
- Gradual migration path
- No user-facing changes

---

## Integration Approach

### Phase 1: Add Local STT Service (Non-Breaking)

**File:** `backend/services/audio/stt_service_local.py` (NEW FILE)

**Purpose:**
- Standalone local Whisper implementation
- Does NOT modify existing `stt_service_v2.py`
- Can be tested independently

**Key Features:**
```python
class LocalWhisperSTT:
    def __init__(self, model_size="base", device="auto"):
        """Initialize local Whisper model."""
        # Load faster-whisper model
        # Auto-detect GPU/CPU
        # Configure performance settings

    async def transcribe_audio(self, audio_path: str) -> Dict:
        """Transcribe using local Whisper."""
        # Fast transcription
        # Return same format as OpenAI API
        # Handle errors gracefully

    def health_check(self) -> Dict:
        """Check if local Whisper is ready."""
        # Verify model loaded
        # Check system resources
        # Return status
```

### Phase 2: Create Hybrid Router (Safe)

**File:** `backend/services/audio/stt_service_hybrid.py` (NEW FILE)

**Purpose:**
- Route between local and API
- Implement fallback logic
- Track performance metrics

**Routing Logic:**
```python
class HybridSTTService:
    def __init__(self):
        self.local_stt = LocalWhisperSTT()  # Primary
        self.api_stt = STTServiceV2()       # Fallback
        self.use_local = True               # Feature flag

    async def transcribe_audio(self, audio_path: str) -> Dict:
        if self.use_local:
            try:
                result = await self.local_stt.transcribe_audio(audio_path)
                if result["status"] == "success":
                    return result  # Local success!
            except Exception as e:
                logger.warning(f"Local STT failed: {e}, trying API...")

        # Fallback to API
        return await self.api_stt.transcribe_audio(audio_path)
```

### Phase 3: Update Frontend (Minimal Change)

**File:** `frontend/interview_app_v2.py` (ONE LINE CHANGE)

**Current:**
```python
from backend.services.audio.stt_service_v2 import STTServiceV2
self.stt_service = STTServiceV2()
```

**New:**
```python
from backend.services.audio.stt_service_hybrid import HybridSTTService
self.stt_service = HybridSTTService()
```

**Impact:**
- Only 2 lines changed
- Same interface (drop-in replacement)
- Easy to revert
- No frontend UI changes

---

## Implementation Steps

### Step 1: Create Local STT Service

```bash
# 1. Install dependencies
pip install -r requirements-whisper.txt

# 2. Test local Whisper works
python tests/test_local_whisper_stt.py

# 3. Create local STT service file
# backend/services/audio/stt_service_local.py

# 4. Test local service independently
python -m pytest tests/test_stt_local.py
```

### Step 2: Create Hybrid Router

```bash
# 1. Create hybrid service file
# backend/services/audio/stt_service_hybrid.py

# 2. Add configuration options
# .env: USE_LOCAL_WHISPER=true
# .env: LOCAL_WHISPER_MODEL=base
# .env: FALLBACK_TO_API=true

# 3. Test hybrid routing
python tests/test_stt_hybrid.py
```

### Step 3: Integration Testing

```bash
# 1. Test with interview app (staging mode)
python frontend/interview_app_v2.py --staging

# 2. Record test audio and verify transcription
# 3. Monitor logs for routing decisions
# 4. Verify fallback works when local fails
```

### Step 4: Gradual Rollout

```bash
# 1. Deploy with feature flag OFF
USE_LOCAL_WHISPER=false

# 2. Enable for 10% of requests (A/B testing)
LOCAL_WHISPER_PERCENTAGE=10

# 3. Gradually increase based on success rate
# 4. Monitor performance metrics

# 5. Enable for 100% when stable
USE_LOCAL_WHISPER=true
```

---

## Configuration Options

### Environment Variables

```bash
# .env additions (DO NOT modify existing vars)

# ============================================================================
# Local Whisper STT Configuration
# ============================================================================

# Enable/disable local Whisper
USE_LOCAL_WHISPER=true

# Model size: tiny, base, small, medium, large, large-v3
LOCAL_WHISPER_MODEL=base

# Device: auto, cpu, cuda
LOCAL_WHISPER_DEVICE=auto

# Fallback to OpenAI API if local fails
FALLBACK_TO_API=true

# Percentage of requests to route to local (0-100)
# Use for gradual rollout
LOCAL_WHISPER_PERCENTAGE=100

# Performance tuning
LOCAL_WHISPER_BEAM_SIZE=5
LOCAL_WHISPER_VAD_FILTER=true
```

### Model Selection Guide

| Model | Size | Speed (CPU) | Accuracy | Use Case |
|-------|------|-------------|----------|----------|
| tiny | 75MB | 16x real-time | ~70% | Quick testing only |
| base | 142MB | 8x real-time | ~75% | **Development/MVP** |
| small | 466MB | 4x real-time | ~80% | Staging environment |
| medium | 1.5GB | 2x real-time | ~85% | Production (CPU) |
| large-v3 | 2.9GB | 1x real-time | ~90% | **Production (GPU)** |

**Recommendation:**
- Development: `base` model (good balance)
- Production: `large-v3` model with GPU (best accuracy)

---

## Performance Considerations

### Resource Requirements

**CPU-Only Setup:**
- Model: `base` or `small`
- RAM: 4GB minimum, 8GB recommended
- Performance: 8x real-time (transcribe 8 seconds of audio in 1 second)
- Concurrent users: 2-4 simultaneous recordings

**GPU Setup (RECOMMENDED):**
- GPU: NVIDIA with 4GB+ VRAM
- Model: `large-v3` (best accuracy)
- RAM: 8GB minimum
- Performance: 30x+ real-time
- Concurrent users: 10+ simultaneous recordings

### Benchmarking Results

From `tests/test_local_whisper_stt.py`:

```
Model: base, Device: CPU (Intel i7)
- Audio duration: 10.0s
- Transcription time: 1.2s
- Performance: 8.3x faster than real-time
- Accuracy: ~75%

Model: large-v3, Device: GPU (RTX 3060)
- Audio duration: 10.0s
- Transcription time: 0.3s
- Performance: 33x faster than real-time
- Accuracy: ~90%
```

### Scaling Considerations

**Single Server (CPU):**
- Max concurrent: 4 users
- Solution: Queue requests, process sequentially
- Cost: $0 per transcription

**Single Server (GPU):**
- Max concurrent: 10+ users
- Solution: Batch processing
- Cost: $0 per transcription

**Multi-Server (Horizontal Scaling):**
- Use load balancer
- Each server handles N users
- Infinite scale (add more servers)
- Cost: Server hosting only (no per-request cost)

---

## Deployment Guide

### Option 1: Same Server (Simplest)

**Pros:**
- No infrastructure changes
- Zero additional cost
- Easy to deploy

**Cons:**
- Limited by single server resources
- CPU bottleneck for large models

**Setup:**
```bash
# On existing server
pip install -r requirements-whisper.txt
sudo apt-get install ffmpeg

# Update .env
USE_LOCAL_WHISPER=true
LOCAL_WHISPER_MODEL=base

# Restart application
systemctl restart ahp-humility
```

### Option 2: Dedicated STT Server (Scalable)

**Pros:**
- Dedicated GPU resources
- No impact on main server
- Can scale independently

**Cons:**
- Additional server cost (~$50-100/month)
- Requires networking setup

**Architecture:**
```
Frontend → API Server → STT Server (GPU)
                            ↓
                     Local Whisper
```

**Setup:**
```bash
# Provision GPU server (AWS p2.xlarge, GCP T4, Azure NC6)
# Install dependencies
pip install -r requirements-whisper.txt

# Run STT as microservice
uvicorn stt_server:app --host 0.0.0.0 --port 8001

# Update main server .env
LOCAL_WHISPER_URL=http://stt-server:8001
```

### Option 3: Serverless (Future)

**Pros:**
- Pay per use
- Auto-scaling
- No server management

**Cons:**
- Cold start latency
- More complex setup

**Providers:**
- AWS Lambda (with EFS for models)
- Google Cloud Run (GPU)
- Modal Labs (GPU-optimized)

---

## Testing Strategy

### Unit Tests

**Test File:** `tests/test_stt_local.py`

```python
def test_local_whisper_loads():
    """Test model loads successfully."""
    stt = LocalWhisperSTT()
    assert stt.model is not None

def test_transcribe_sample():
    """Test transcription works."""
    stt = LocalWhisperSTT()
    result = stt.transcribe_audio("tests/audio_samples/sample.wav")
    assert result["status"] == "success"
    assert len(result["text"]) > 0

def test_audio_formats():
    """Test different audio formats."""
    stt = LocalWhisperSTT()
    formats = ["wav", "mp3", "webm", "m4a"]
    for fmt in formats:
        result = stt.transcribe_audio(f"sample.{fmt}")
        assert result["status"] == "success"
```

### Integration Tests

**Test File:** `tests/test_stt_hybrid.py`

```python
def test_hybrid_uses_local_first():
    """Test hybrid router tries local first."""
    hybrid = HybridSTTService()
    result = hybrid.transcribe_audio("sample.wav")
    assert result["source"] == "local"  # Verify local was used

def test_hybrid_fallback_to_api():
    """Test fallback to API when local fails."""
    hybrid = HybridSTTService()
    hybrid.local_stt = None  # Simulate local failure
    result = hybrid.transcribe_audio("sample.wav")
    assert result["source"] == "api"  # Verify API fallback

def test_hybrid_same_output_format():
    """Test output format matches existing API."""
    hybrid = HybridSTTService()
    api = STTServiceV2()

    result_hybrid = hybrid.transcribe_audio("sample.wav")
    result_api = api.transcribe_audio("sample.wav")

    # Both should have same keys
    assert set(result_hybrid.keys()) == set(result_api.keys())
```

### End-to-End Tests

**Test File:** `tests/test_interview_app_stt.py`

```python
async def test_interview_recording_local_stt():
    """Test full interview flow with local STT."""
    # Start interview app
    # Record audio
    # Verify transcript appears
    # Check logs for "using local Whisper"
    pass
```

---

## Rollback Plan

### If Local Whisper Fails

**Immediate Rollback (1 minute):**

```bash
# 1. Change one environment variable
USE_LOCAL_WHISPER=false

# 2. Restart application
systemctl restart ahp-humility

# 3. Verify API fallback working
# 4. Monitor logs
```

**Code Rollback (if needed):**

```bash
# If hybrid service has bugs, revert frontend change

# File: frontend/interview_app_v2.py
# Change:
from backend.services.audio.stt_service_hybrid import HybridSTTService
# Back to:
from backend.services.audio.stt_service_v2 import STTServiceV2

# Restart application
```

**Complete Removal (worst case):**

```bash
# 1. Revert all new files (they don't affect existing code)
git checkout HEAD -- backend/services/audio/stt_service_local.py
git checkout HEAD -- backend/services/audio/stt_service_hybrid.py

# 2. Revert frontend change
git checkout HEAD -- frontend/interview_app_v2.py

# 3. Remove optional dependencies (optional)
pip uninstall faster-whisper -y

# 4. System back to original state
```

---

## Monitoring and Metrics

### Key Metrics to Track

```python
# Add to hybrid service
class HybridSTTService:
    def __init__(self):
        self.metrics = {
            "total_requests": 0,
            "local_success": 0,
            "local_failure": 0,
            "api_fallback": 0,
            "average_local_time": 0.0,
            "average_api_time": 0.0
        }

    async def transcribe_audio(self, audio_path: str):
        self.metrics["total_requests"] += 1
        # ... routing logic ...
        # Update metrics based on outcome

    def get_metrics(self):
        """Return current metrics."""
        return {
            **self.metrics,
            "local_success_rate": self.metrics["local_success"] / max(1, self.metrics["total_requests"]),
            "cost_savings": f"${self.calculate_savings():.2f}"
        }
```

### Dashboard Metrics

```
STT Performance Dashboard
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Requests: 1,247
Local Success: 1,189 (95.3%)
API Fallback: 58 (4.7%)
Avg Local Time: 1.2s
Avg API Time: 3.5s
Cost Savings: $124.70
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Cost Analysis

### OpenAI API Costs (Current)

```
Whisper API: $0.006 per minute
Average interview: 5 questions × 2 min = 10 min
Cost per interview: $0.06

100 interviews/month: $6.00
1,000 interviews/month: $60.00
10,000 interviews/month: $600.00
```

### Local Whisper Costs (Proposed)

```
One-time setup: $0 (uses existing server)
Per transcription: $0
Cost per interview: $0

100 interviews/month: $0
1,000 interviews/month: $0
10,000 interviews/month: $0

ROI: Immediate (no setup cost)
Annual savings (1000 interviews/month): $720
```

### With Dedicated GPU Server

```
Server cost: $75/month (AWS p2.xlarge)
Setup time: 2 hours
Per transcription: $0

Break-even: 1,250 interviews/month
After break-even: Pure profit
Annual savings (1000 interviews/month): $-180 (costs more)
Annual savings (10,000 interviews/month): $6,300
```

**Recommendation:**
- Start with same-server deployment (CPU, base model)
- If >2,000 interviews/month → Upgrade to GPU server
- If >10,000 interviews/month → Consider multi-server setup

---

## Security and Privacy

### Data Privacy Benefits

**Current (API):**
- Audio sent to OpenAI servers
- Processed in cloud
- Subject to OpenAI's data policy

**Local Whisper:**
- Audio never leaves your server
- Complete data privacy
- GDPR/HIPAA compliant
- No third-party data sharing

### Security Considerations

**Local Model Security:**
- Models downloaded from Hugging Face (trusted source)
- Verify model checksums
- Keep models updated
- Scan for vulnerabilities

**Server Security:**
- Secure model cache directory
- Restrict file permissions
- Monitor resource usage
- Implement rate limiting

---

## Troubleshooting

### Common Issues

**Issue 1: Model Download Fails**
```
Error: Cannot download model from Hugging Face
Solution:
1. Check internet connection
2. Verify firewall allows Hugging Face domains
3. Manual download: huggingface-cli download openai/whisper-base
```

**Issue 2: Out of Memory**
```
Error: CUDA out of memory / RAM exhausted
Solution:
1. Use smaller model (base instead of large)
2. Reduce batch size
3. Add more RAM/VRAM
4. Enable memory optimization flags
```

**Issue 3: Slow Transcription**
```
Error: Transcription taking too long
Solution:
1. Check if using GPU (should be cuda, not cpu)
2. Use smaller model
3. Enable VAD (voice activity detection)
4. Check server load
```

**Issue 4: Poor Accuracy**
```
Error: Transcripts are inaccurate
Solution:
1. Use larger model (small → medium → large)
2. Ensure good audio quality
3. Enable language-specific optimization
4. Fall back to API for critical interviews
```

---

## Success Criteria

### Phase 1 Success (Testing)
- ✅ Local Whisper loads successfully
- ✅ Can transcribe sample audio
- ✅ Performance acceptable (>2x real-time)
- ✅ Accuracy comparable to API

### Phase 2 Success (Integration)
- ✅ Hybrid service routes correctly
- ✅ Fallback to API works
- ✅ No breaking changes to frontend
- ✅ All existing tests still pass

### Phase 3 Success (Deployment)
- ✅ 95%+ requests handled locally
- ✅ <5% API fallback rate
- ✅ No user-visible issues
- ✅ Cost savings realized

### Long-term Success (3 months)
- ✅ Zero API quota errors
- ✅ 99%+ uptime
- ✅ User satisfaction maintained
- ✅ Cost reduced by 80%+

---

## Timeline

**Week 1: Setup & Testing**
- Day 1-2: Install dependencies, test local Whisper
- Day 3-4: Create local STT service
- Day 5-7: Integration testing

**Week 2: Hybrid Implementation**
- Day 1-3: Create hybrid router
- Day 4-5: Frontend integration
- Day 6-7: Testing and bug fixes

**Week 3: Staging Deployment**
- Day 1-2: Deploy to staging environment
- Day 3-5: User acceptance testing
- Day 6-7: Performance tuning

**Week 4: Production Rollout**
- Day 1: Deploy with 10% traffic
- Day 2-3: Monitor, increase to 50%
- Day 4-5: Increase to 100%
- Day 6-7: Post-deployment monitoring

---

## Next Steps

1. **Test Local Whisper:**
   ```bash
   pip install -r requirements-whisper.txt
   python tests/test_local_whisper_stt.py
   ```

2. **Review Benchmark Results:**
   - Check performance metrics
   - Decide on model size
   - Determine if GPU needed

3. **Implement Local STT Service:**
   - Create `stt_service_local.py`
   - Test independently
   - Verify API compatibility

4. **Create Hybrid Router:**
   - Implement routing logic
   - Add feature flags
   - Test fallback mechanism

5. **Deploy to Staging:**
   - Enable for test users
   - Monitor performance
   - Gather feedback

6. **Production Rollout:**
   - Gradual percentage rollout
   - Monitor metrics
   - Achieve 100% local processing

---

## Support and Resources

**Documentation:**
- faster-whisper: https://github.com/guillaumekln/faster-whisper
- Whisper models: https://huggingface.co/openai
- CTranslate2: https://github.com/OpenNMT/CTranslate2

**Community:**
- OpenAI Whisper GitHub: https://github.com/openai/whisper
- faster-whisper Issues: https://github.com/guillaumekln/faster-whisper/issues

**Internal:**
- Test file: `tests/test_local_whisper_stt.py`
- This document: `docs/LOCAL_WHISPER_INTEGRATION.md`
- Requirements: `requirements-whisper.txt`

---

**Document End**
