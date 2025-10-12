#!/bin/bash
# Run tests with clean environment and correct API key from .env

# Unset any existing OPENAI_API_KEY
unset OPENAI_API_KEY

# Load the correct key from .env
cd /home/sanjay/Documents/ahp/shake/ahp-humility
source <(grep -v '^#' .env | grep 'OPENAI_API_KEY=' | head -1)

# Verify key is loaded
echo "Using API key: ${OPENAI_API_KEY:0:15}...${OPENAI_API_KEY: -4}"

# Run the full test suite
python3 tests/test_production_validation.py "$@"
