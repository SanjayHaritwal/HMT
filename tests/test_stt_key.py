#!/usr/bin/env python3
"""Quick test to see STT service API key logging."""

import sys
import logging
from pathlib import Path

# Setup logging FIRST
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    force=True
)

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load .env
from dotenv import load_dotenv
load_dotenv(project_root / '.env', override=True)

# Import and initialize STT
from backend.services.audio.stt_service import STTService

print("=" * 80)
print("INITIALIZING STT SERVICE TO CHECK API KEY LOADING")
print("=" * 80)

stt = STTService()

print("=" * 80)
print("STT SERVICE INITIALIZED SUCCESSFULLY")
print(f"Has API Key: {stt.has_api_key}")
print(f"Model: {stt.model}")
print("=" * 80)
