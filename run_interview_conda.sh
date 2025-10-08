#!/bin/bash
# Run interview app with conda matter + venv activation
cd /home/sanjay/Documents/ahp/shake/ahp-humility

# Activate conda matter
source /home/sanjay/miniconda3/bin/activate matter

# Activate venv (which uses matter's Python)
source venv/bin/activate

# Set PYTHONPATH
export PYTHONPATH=/home/sanjay/Documents/ahp/shake/ahp-humility

# Run the app
python frontend/interview_app_enhanced.py
