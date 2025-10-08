#!/bin/bash
# Launch Gradio Whisper STT Test Interface
# Run this script to start the web-based testing interface

echo "=================================================="
echo "  🎤 Local Whisper STT - Gradio Test Interface"
echo "=================================================="
echo ""
echo "Starting web interface..."
echo "Once started, open: http://localhost:7860"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python tests/gradio_whisper_test.py
