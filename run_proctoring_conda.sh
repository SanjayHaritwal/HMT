#!/bin/bash
# Run proctoring app with conda matter + venv activation
cd /home/sanjay/Documents/ahp/shake/ahp-humility

# Activate conda matter
source /home/sanjay/miniconda3/bin/activate matter

# Activate venv (which uses matter's Python)
source venv/bin/activate

# Set PYTHONPATH
export PYTHONPATH=/home/sanjay/Documents/ahp/shake/ahp-humility

# Run the app
python tests/proctoring_lab_app.py
