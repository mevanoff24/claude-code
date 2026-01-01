#!/bin/bash
# Run script for Claude Code

# Set up Python path
export PYTHONPATH="$(dirname "$0")/..:$PYTHONPATH"

# Run main.py
python3 "$(dirname "$0")/main.py" "$@"
