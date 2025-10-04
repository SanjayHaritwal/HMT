#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified Launcher for AHP Humility Interview Assistant.

Starts both FastAPI backend and Gradio frontend with health checks.
"""

import os
import sys
import time
import signal
import logging
import subprocess
import webbrowser
from pathlib import Path
from typing import Optional
from datetime import datetime
import requests
from dotenv import load_dotenv

# Configuration
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Service configuration
API_PORT = int(os.getenv('API_PORT', 8000))
GRADIO_PORT = int(os.getenv('GRADIO_PORT', 7860))
APP_ENV = os.getenv('APP_ENV', 'development')

API_URL = f"http://localhost:{API_PORT}"
GRADIO_URL = f"http://localhost:{GRADIO_PORT}"
API_HEALTH_URL = f"{API_URL}/health"

# Process references
api_process: Optional[subprocess.Popen] = None
gradio_process: Optional[subprocess.Popen] = None
shutdown_requested = False

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully."""
    global shutdown_requested
    if not shutdown_requested:
        shutdown_requested = True
        logger.info("\n[STOP] Shutdown requested...")
        cleanup_and_exit()

def cleanup_and_exit():
    """Cleanup resources and exit."""
    global api_process, gradio_process
    
    logger.info("Stopping services...")
    
    if gradio_process:
        try:
            gradio_process.terminate()
            gradio_process.wait(timeout=5)
            logger.info("[OK] Gradio UI stopped")
        except:
            gradio_process.kill()
    
    if api_process:
        try:
            api_process.terminate()
            api_process.wait(timeout=5)
            logger.info("[OK] API server stopped")
        except:
            api_process.kill()
    
    logger.info("[OK] Cleanup complete")
    sys.exit(0)

def validate_environment() -> bool:
    """Validate required environment variables."""
    logger.info("[CHECK] Validating environment...")
    
    openai_key = os.getenv('OPENAI_API_KEY')
    openrouter_key = os.getenv('OPENROUTER_API_KEY')
    
    if not openai_key and not openrouter_key:
        logger.error("[ERROR] No LLM API key found")
        return False
    
    if openai_key:
        logger.info("[OK] OpenAI API key found")
    if openrouter_key:
        logger.info("[OK] OpenRouter API key found")
    
    eleven_key = os.getenv('ELEVEN_API_KEY')
    if eleven_key:
        logger.info("[OK] ElevenLabs API key found")
    else:
        logger.warning("[WARN] No ElevenLabs API key (fallback mode)")
    
    # Check directories
    required_dirs = ['backend/core/prompts', 'configs', 'data']
    for dir_path in required_dirs:
        if not (PROJECT_ROOT / dir_path).exists():
            logger.error(f"[ERROR] Missing directory: {dir_path}")
            return False
        logger.info(f"[OK] Directory exists: {dir_path}")
    
    logger.info("[OK] Environment validation passed")
    return True

def initialize_directories():
    """Create necessary directories."""
    logger.info("[INIT] Initializing directories...")
    
    directories = [
        'data/sessions', 'data/recordings', 'data/reports',
        'data/audio', 'data/tts', 'data/cache', 'frontend/static'
    ]
    
    for directory in directories:
        (PROJECT_ROOT / directory).mkdir(parents=True, exist_ok=True)
    
    logger.info(f"[OK] Created {len(directories)} directories")

def check_api_health(max_retries=30) -> bool:
    """Check if API server is healthy."""
    logger.info("Checking API health...")
    
    for attempt in range(max_retries):
        try:
            response = requests.get(API_HEALTH_URL, timeout=2)
            if response.status_code == 200:
                logger.info("[OK] API server healthy")
                return True
        except:
            if attempt < max_retries - 1:
                time.sleep(1)
    
    logger.error("[ERROR] API server health check failed")
    return False

def check_gradio_health(max_retries=30) -> bool:
    """Check if Gradio UI is accessible."""
    logger.info("Checking Gradio UI...")
    
    for attempt in range(max_retries):
        try:
            response = requests.get(GRADIO_URL, timeout=2)
            if response.status_code == 200:
                logger.info("[OK] Gradio UI accessible")
                return True
        except:
            if attempt < max_retries - 1:
                time.sleep(1)
    
    logger.error("[ERROR] Gradio UI health check failed")
    return False

def start_api_server() -> subprocess.Popen:
    """Start the FastAPI backend server."""
    logger.info("[START] Starting API server...")
    
    env = os.environ.copy()
    env['PYTHONPATH'] = str(PROJECT_ROOT)
    
    process = subprocess.Popen(
        [sys.executable, '-m', 'backend.api.app'],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True
    )
    
    logger.info(f"[OK] API server started (PID: {process.pid})")
    return process

def start_gradio_ui() -> subprocess.Popen:
    """Start the Gradio frontend."""
    logger.info("[START] Starting Gradio UI...")
    
    env = os.environ.copy()
    env['PYTHONPATH'] = str(PROJECT_ROOT)
    
    process = subprocess.Popen(
        [sys.executable, 'frontend/gradio_app.py'],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True
    )
    
    logger.info(f"[OK] Gradio UI started (PID: {process.pid})")
    return process

def display_banner():
    """Display startup banner."""
    print("\n" + "=" * 80)
    print("AHP HUMILITY INTERVIEW ASSISTANT")
    print("=" * 80)
    print(f"\nEnvironment: {APP_ENV.upper()}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nServices:")
    print(f"  API Server:  {API_URL}")
    print(f"  Gradio UI:   {GRADIO_URL}")
    print(f"  API Docs:    {API_URL}/api/docs")
    print(f"\nPress Ctrl+C to stop all services")
    print("=" * 80 + "\n")

def main():
    """Main application entry point."""
    global api_process, gradio_process
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        print("\n[START] Starting AHP Humility Interview Assistant...\n")
        
        if not validate_environment():
            logger.error("[ERROR] Environment validation failed")
            sys.exit(1)
        
        initialize_directories()
        
        # Start API server
        api_process = start_api_server()
        if not check_api_health():
            logger.error("API server failed to start")
            cleanup_and_exit()
        
        # Start Gradio UI
        gradio_process = start_gradio_ui()
        if not check_gradio_health():
            logger.error("Gradio UI failed to start")
            cleanup_and_exit()
        
        display_banner()
        
        # Open browser
        import threading
        threading.Thread(
            target=lambda: (time.sleep(3), webbrowser.open(GRADIO_URL)),
            daemon=True
        ).start()
        
        logger.info("[WATCH] Monitoring services... (Ctrl+C to stop)")
        
        while not shutdown_requested:
            time.sleep(5)
            if api_process.poll() is not None:
                logger.error("[ERROR] API server crashed")
                cleanup_and_exit()
            if gradio_process.poll() is not None:
                logger.error("[ERROR] Gradio UI crashed")
                cleanup_and_exit()
    
    except KeyboardInterrupt:
        logger.info("\n[STOP] Received shutdown signal")
        cleanup_and_exit()
    except Exception as e:
        logger.error(f"[ERROR] Fatal error: {e}")
        cleanup_and_exit()

if __name__ == "__main__":
    main()
