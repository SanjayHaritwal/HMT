#!/bin/bash

echo "=== Environment Test ==="
echo ""

# Test 1: Direct venv activation (RECOMMENDED)
echo "Test 1: Using venv directly (RECOMMENDED)"
source venv/bin/activate
which python
python --version
python -c "import gradio, mediapipe, cv2, webrtcvad; print('✅ All packages available')" 2>&1
deactivate
echo ""

# Test 2: Conda + venv (what user is doing)
echo "Test 2: Using conda matter + venv"
source /home/sanjay/miniconda3/bin/activate matter
source venv/bin/activate
which python
python --version
python -c "import gradio, mediapipe, cv2, webrtcvad; print('✅ All packages available')" 2>&1
deactivate
conda deactivate
echo ""

# Test 3: Just conda matter (missing packages)
echo "Test 3: Using only conda matter"
source /home/sanjay/miniconda3/bin/activate matter
which python
python --version
python -c "import gradio, mediapipe, cv2, webrtcvad; print('✅ All packages available')" 2>&1
conda deactivate
echo ""

echo "=== Test Complete ==="
