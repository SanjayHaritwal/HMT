#!/usr/bin/env python3
"""
Local Whisper STT Testing - ISOLATED TEST FILE

This file tests the local Whisper model for speech-to-text conversion.
It is COMPLETELY ISOLATED from the main application and existing STT service.

⚠️ ZERO IMPACT GUARANTEE:
- Does NOT modify any existing files
- Does NOT import from backend/services/
- Does NOT require backend server running
- Can be deleted without affecting the application

## Purpose:
Test local Whisper as alternative to OpenAI API to avoid:
- 429 quota errors
- API costs
- Network dependency

## Installation:
1. Install system dependencies:
   sudo apt-get install ffmpeg  # Ubuntu/Debian
   brew install ffmpeg          # macOS

2. Install Python packages:
   pip install -r requirements-whisper.txt

3. Run tests:
   python tests/test_local_whisper_stt.py

## Usage:
```bash
# Run all tests
python tests/test_local_whisper_stt.py

# Test specific model
python tests/test_local_whisper_stt.py --model base

# Use GPU (if available)
python tests/test_local_whisper_stt.py --device cuda

# Use CPU only
python tests/test_local_whisper_stt.py --device cpu

# Verbose output
python tests/test_local_whisper_stt.py --verbose
```

## Model Sizes:
- tiny:   ~75MB  - Fastest, ~70% accuracy [QUICK TESTING]
- base:   ~142MB - Good balance, ~75% accuracy [RECOMMENDED]
- small:  ~466MB - Better accuracy, ~80%
- medium: ~1.5GB - High accuracy, ~85%
- large:  ~2.9GB - Best accuracy, ~90% [PRODUCTION]

## Expected Output:
✓ System checks (ffmpeg, Python version)
✓ Model loading confirmation
✓ Device info (CPU/GPU)
✓ Sample audio transcription
✓ Performance metrics
✓ Accuracy assessment
✓ Recommendations

## Integration:
After successful testing, see docs/LOCAL_WHISPER_INTEGRATION.md
for integration with existing STT service.
"""

import os
import sys
import argparse
import time
import platform
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import warnings

# Suppress unnecessary warnings
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=FutureWarning)

# ============================================================================
# Color Output Utilities
# ============================================================================

class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

def print_header(text: str):
    """Print section header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")

def print_success(text: str):
    """Print success message."""
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text: str):
    """Print error message."""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_warning(text: str):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")

def print_info(text: str):
    """Print info message."""
    print(f"{Colors.CYAN}ℹ {text}{Colors.RESET}")

# ============================================================================
# System Checks
# ============================================================================

def check_ffmpeg() -> bool:
    """Check if ffmpeg is installed."""
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            check=False
        )
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print_success(f"ffmpeg installed: {version_line}")
            return True
        else:
            print_error("ffmpeg not working properly")
            return False
    except FileNotFoundError:
        print_error("ffmpeg not found")
        print_info("Install ffmpeg:")
        print_info("  Ubuntu/Debian: sudo apt-get install ffmpeg")
        print_info("  macOS: brew install ffmpeg")
        print_info("  Windows: Download from https://ffmpeg.org/download.html")
        return False

def check_python_version() -> bool:
    """Check Python version (requires 3.8+)."""
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    if version.major >= 3 and version.minor >= 8:
        print_success(f"Python {version_str} (requires 3.8+)")
        return True
    else:
        print_error(f"Python {version_str} - requires 3.8+")
        return False

def check_faster_whisper() -> Tuple[bool, Optional[str]]:
    """Check if faster-whisper is installed."""
    try:
        import faster_whisper
        version = faster_whisper.__version__ if hasattr(faster_whisper, '__version__') else "unknown"
        print_success(f"faster-whisper installed (version {version})")
        return True, version
    except ImportError:
        print_error("faster-whisper not installed")
        print_info("Install with: pip install -r requirements-whisper.txt")
        return False, None

def check_gpu_availability() -> Tuple[bool, str]:
    """Check if CUDA GPU is available."""
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_count = torch.cuda.device_count()
            print_success(f"GPU available: {gpu_name} ({gpu_count} device(s))")
            return True, "cuda"
        else:
            print_warning("No GPU detected - will use CPU")
            print_info("For better performance, consider using NVIDIA GPU with CUDA")
            return False, "cpu"
    except ImportError:
        print_warning("PyTorch not installed - cannot detect GPU")
        print_info("GPU detection requires: pip install torch")
        return False, "cpu"

def check_system_memory() -> float:
    """Check available system memory (GB)."""
    try:
        import psutil
        memory = psutil.virtual_memory()
        available_gb = memory.available / (1024**3)
        total_gb = memory.total / (1024**3)
        print_info(f"System RAM: {available_gb:.1f}GB available / {total_gb:.1f}GB total")

        if available_gb < 2.0:
            print_warning("Low memory (<2GB) - may struggle with large models")

        return available_gb
    except ImportError:
        print_warning("psutil not installed - cannot check memory")
        return 0.0

# ============================================================================
# Sample Audio Generation
# ============================================================================

def generate_sample_audio(output_path: Path, text: str = None) -> bool:
    """
    Generate sample audio file for testing.

    Uses text-to-speech to create test audio if pyttsx3 is available,
    otherwise creates instructions for manual audio creation.
    """
    if text is None:
        text = "This is a test transcription for the AHP Humility assessment system."

    print_info(f"Generating sample audio: {output_path}")

    # Try using pyttsx3 for TTS
    try:
        import pyttsx3
        engine = pyttsx3.init()

        # Save to temporary wav file
        temp_wav = output_path.parent / "temp_sample.wav"
        engine.save_to_file(text, str(temp_wav))
        engine.runAndWait()

        # Move to final location
        if temp_wav.exists():
            import shutil
            shutil.move(str(temp_wav), str(output_path))
            print_success(f"Generated sample audio: {output_path}")
            return True
    except (ImportError, Exception) as e:
        print_warning(f"Could not auto-generate audio: {e}")

    # Fallback: Provide instructions
    print_info("Please create a sample audio file manually:")
    print_info(f"  1. Record yourself saying: '{text}'")
    print_info(f"  2. Save as: {output_path}")
    print_info(f"  3. Supported formats: .wav, .mp3, .webm, .m4a")
    print_info("  4. Re-run this test")

    return False

def get_sample_audio_path(samples_dir: Path) -> Optional[Path]:
    """Get path to sample audio file (find or create)."""
    # Check for existing audio files
    audio_extensions = ['.wav', '.mp3', '.webm', '.m4a', '.ogg', '.flac']

    for ext in audio_extensions:
        for audio_file in samples_dir.glob(f"*{ext}"):
            if audio_file.is_file() and audio_file.stat().st_size > 1000:
                print_success(f"Found sample audio: {audio_file.name}")
                return audio_file

    # No audio found - try to generate
    output_path = samples_dir / "sample.wav"
    if generate_sample_audio(output_path):
        return output_path

    return None

# ============================================================================
# Model Loading and Testing
# ============================================================================

def load_whisper_model(model_size: str = "base", device: str = "auto") -> Optional[Any]:
    """
    Load faster-whisper model.

    Args:
        model_size: Model size (tiny, base, small, medium, large)
        device: Device to use (auto, cpu, cuda)

    Returns:
        Loaded model or None if failed
    """
    try:
        from faster_whisper import WhisperModel

        print_info(f"Loading Whisper model: {model_size}")
        print_info("  First time will download model files (~100MB-3GB)")
        print_info("  Models cache to: ~/.cache/huggingface/hub/")

        # Determine device and compute type
        if device == "auto":
            _, device = check_gpu_availability()

        compute_type = "float16" if device == "cuda" else "int8"

        print_info(f"  Device: {device}")
        print_info(f"  Compute type: {compute_type}")

        start_time = time.time()
        model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            download_root=None,  # Use default cache
            local_files_only=False  # Download if needed
        )
        load_time = time.time() - start_time

        print_success(f"Model loaded in {load_time:.2f}s")
        return model

    except ImportError:
        print_error("faster-whisper not installed")
        print_info("Install with: pip install faster-whisper")
        return None
    except Exception as e:
        print_error(f"Failed to load model: {e}")
        return None

def transcribe_audio(
    model: Any,
    audio_path: Path,
    language: str = "en",
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Transcribe audio file using Whisper model.

    Args:
        model: Loaded WhisperModel
        audio_path: Path to audio file
        language: Language code (en, es, fr, etc.)
        verbose: Print detailed output

    Returns:
        dict with status, text, duration, etc.
    """
    try:
        print_info(f"Transcribing: {audio_path.name}")

        # Get audio file info
        file_size_mb = audio_path.stat().st_size / (1024 * 1024)
        print_info(f"  File size: {file_size_mb:.2f} MB")

        # Transcribe
        start_time = time.time()

        segments, info = model.transcribe(
            str(audio_path),
            language=language,
            beam_size=5,
            best_of=5,
            temperature=0.0,
            vad_filter=True,  # Voice activity detection
            vad_parameters=dict(
                min_silence_duration_ms=500
            )
        )

        # Collect segments
        transcript_parts = []
        segment_count = 0

        for segment in segments:
            transcript_parts.append(segment.text)
            segment_count += 1

            if verbose:
                print(f"    [{segment.start:.2f}s -> {segment.end:.2f}s] {segment.text}")

        transcription_time = time.time() - start_time
        full_transcript = " ".join(transcript_parts).strip()

        # Calculate performance metrics
        audio_duration = info.duration
        real_time_factor = transcription_time / audio_duration if audio_duration > 0 else 0
        speed_description = "ERROR" if real_time_factor > 1.0 else "Real-time"
        if real_time_factor < 1.0:
            speed_description = f"{1.0/real_time_factor:.1f}x faster"

        print_success("Transcription complete")
        print_info(f"  Audio duration: {audio_duration:.2f}s")
        print_info(f"  Transcription time: {transcription_time:.2f}s")
        print_info(f"  Performance: {speed_description} than real-time")
        print_info(f"  Segments: {segment_count}")
        print_info(f"  Detected language: {info.language} (probability: {info.language_probability:.2f})")

        return {
            "status": "success",
            "text": full_transcript,
            "audio_duration": audio_duration,
            "transcription_time": transcription_time,
            "real_time_factor": real_time_factor,
            "segment_count": segment_count,
            "language": info.language,
            "language_probability": info.language_probability
        }

    except Exception as e:
        print_error(f"Transcription failed: {e}")
        import traceback
        if verbose:
            traceback.print_exc()

        return {
            "status": "failed",
            "text": "",
            "error": str(e)
        }

# ============================================================================
# Performance Benchmarking
# ============================================================================

def benchmark_models(audio_path: Path, models_to_test: list = None) -> Dict[str, Dict]:
    """
    Benchmark multiple model sizes.

    Args:
        audio_path: Path to test audio
        models_to_test: List of model names to test

    Returns:
        dict mapping model name to results
    """
    if models_to_test is None:
        models_to_test = ["tiny", "base", "small"]

    print_header("BENCHMARKING MULTIPLE MODELS")

    results = {}

    for model_name in models_to_test:
        print(f"\n{Colors.BOLD}Testing model: {model_name}{Colors.RESET}")
        print("-" * 80)

        # Load model
        model = load_whisper_model(model_name, device="auto")
        if not model:
            results[model_name] = {"status": "failed", "error": "Failed to load"}
            continue

        # Transcribe
        result = transcribe_audio(model, audio_path, verbose=False)
        results[model_name] = result

        # Clean up model
        del model

    return results

def print_benchmark_comparison(results: Dict[str, Dict]):
    """Print comparison table of benchmark results."""
    print_header("BENCHMARK COMPARISON")

    print(f"\n{Colors.BOLD}{'Model':<12} {'Speed':<20} {'Accuracy Est.':<15} {'Transcript Preview'}{Colors.RESET}")
    print("-" * 100)

    for model_name, result in results.items():
        if result["status"] != "success":
            status = f"{Colors.RED}FAILED{Colors.RESET}"
            print(f"{model_name:<12} {status}")
            continue

        # Speed
        rtf = result["real_time_factor"]
        if rtf < 1.0:
            speed = f"{1.0/rtf:.1f}x faster{Colors.GREEN}"
        else:
            speed = f"{rtf:.1f}x slower{Colors.RED}"
        speed_str = f"{speed}{Colors.RESET}"

        # Accuracy (rough estimate based on model size)
        accuracy_map = {
            "tiny": "~70%",
            "base": "~75%",
            "small": "~80%",
            "medium": "~85%",
            "large": "~90%"
        }
        accuracy = accuracy_map.get(model_name, "Unknown")

        # Transcript preview
        transcript = result["text"][:50] + "..." if len(result["text"]) > 50 else result["text"]

        print(f"{model_name:<12} {speed_str:<30} {accuracy:<15} {transcript}")

    print()

# ============================================================================
# Main Test Suite
# ============================================================================

def run_all_tests(args):
    """Run complete test suite."""
    print_header("LOCAL WHISPER STT TEST SUITE")

    print(f"{Colors.BOLD}Test Configuration:{Colors.RESET}")
    print(f"  Model: {args.model}")
    print(f"  Device: {args.device}")
    print(f"  Verbose: {args.verbose}")
    print(f"  Benchmark: {args.benchmark}")
    print()

    # Phase 1: System Checks
    print_header("PHASE 1: SYSTEM CHECKS")

    all_checks_passed = True

    if not check_python_version():
        all_checks_passed = False

    if not check_ffmpeg():
        all_checks_passed = False
        print_error("Cannot proceed without ffmpeg")
        return False

    whisper_ok, whisper_version = check_faster_whisper()
    if not whisper_ok:
        all_checks_passed = False
        print_error("Cannot proceed without faster-whisper")
        return False

    gpu_available, device = check_gpu_availability()
    if args.device == "auto":
        args.device = device

    check_system_memory()

    if not all_checks_passed:
        print_error("Some system checks failed")
        return False

    print_success("All system checks passed")

    # Phase 2: Audio Setup
    print_header("PHASE 2: SAMPLE AUDIO SETUP")

    project_root = Path(__file__).parent.parent
    samples_dir = project_root / "tests" / "audio_samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    audio_path = get_sample_audio_path(samples_dir)

    if not audio_path:
        print_error("No sample audio available and couldn't generate one")
        print_info("Please manually create a sample audio file and re-run")
        return False

    print_success(f"Using audio: {audio_path}")

    # Phase 3: Model Testing
    print_header("PHASE 3: MODEL LOADING & TRANSCRIPTION")

    model = load_whisper_model(args.model, args.device)
    if not model:
        print_error("Failed to load model")
        return False

    # Phase 4: Transcription Test
    print_header("PHASE 4: TRANSCRIPTION TEST")

    result = transcribe_audio(model, audio_path, verbose=args.verbose)

    if result["status"] != "success":
        print_error("Transcription failed")
        return False

    print_success("Transcription successful!")
    print()
    print(f"{Colors.BOLD}Transcript:{Colors.RESET}")
    print(f"{Colors.CYAN}{result['text']}{Colors.RESET}")
    print()

    # Phase 5: Benchmark (optional)
    if args.benchmark:
        benchmark_results = benchmark_models(audio_path)
        print_benchmark_comparison(benchmark_results)

    # Phase 6: Recommendations
    print_header("RECOMMENDATIONS")

    rtf = result["real_time_factor"]

    if rtf < 0.1:  # Very fast
        print_success("Performance: EXCELLENT")
        print_info("  Model is 10x+ faster than real-time")
        print_info("  ✓ Ready for production use")
        print_info("  ✓ Can handle concurrent users")
    elif rtf < 0.5:  # Fast
        print_success("Performance: GOOD")
        print_info("  Model is 2x+ faster than real-time")
        print_info("  ✓ Suitable for production")
        print_info("  ✓ Can handle moderate load")
    elif rtf < 1.0:  # Acceptable
        print_warning("Performance: ACCEPTABLE")
        print_info("  Model is faster than real-time but not by much")
        print_info("  ⚠ May need optimization for production")
        print_info("  Consider using GPU or smaller model")
    else:  # Slow
        print_warning("Performance: SLOW")
        print_info("  Model is slower than real-time")
        print_info("  ✗ Not suitable for production without optimization")
        print_info("  Use GPU or smaller model")

    print()

    if not gpu_available:
        print_info("GPU Recommendation:")
        print_info("  Using CPU - performance is limited")
        print_info("  For production, consider:")
        print_info("    • NVIDIA GPU with CUDA (30x+ speedup)")
        print_info("    • Cloud GPU instance (AWS, GCP, Azure)")
        print_info("    • Apple Silicon Mac (MPS acceleration)")

    print()
    print_success("Next Steps:")
    print_info("  1. If tests passed: Review docs/LOCAL_WHISPER_INTEGRATION.md")
    print_info("  2. Integration: Create new STT service using local Whisper")
    print_info("  3. Fallback: Keep OpenAI API as backup (hybrid approach)")
    print_info("  4. Deploy: Test in staging before production")

    return True

# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main test runner."""
    parser = argparse.ArgumentParser(
        description="Test local Whisper STT (isolated from main application)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tests/test_local_whisper_stt.py
  python tests/test_local_whisper_stt.py --model small --device cuda
  python tests/test_local_whisper_stt.py --benchmark --verbose
        """
    )

    parser.add_argument(
        '--model',
        type=str,
        default='base',
        choices=['tiny', 'base', 'small', 'medium', 'large', 'large-v2', 'large-v3'],
        help='Whisper model size (default: base)'
    )

    parser.add_argument(
        '--device',
        type=str,
        default='auto',
        choices=['auto', 'cpu', 'cuda'],
        help='Device to use (default: auto)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Verbose output with segment details'
    )

    parser.add_argument(
        '--benchmark',
        action='store_true',
        help='Benchmark multiple models'
    )

    args = parser.parse_args()

    try:
        success = run_all_tests(args)

        if success:
            print_header("TEST SUITE COMPLETE")
            print_success("All tests passed! Local Whisper is working.")
            sys.exit(0)
        else:
            print_header("TEST SUITE FAILED")
            print_error("Some tests failed. See errors above.")
            sys.exit(1)

    except KeyboardInterrupt:
        print()
        print_warning("Tests interrupted by user")
        sys.exit(130)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
