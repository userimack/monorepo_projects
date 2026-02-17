#!/bin/bash

# Activate virtual environment
source .venv/bin/activate

# Run the fetch_papers.py script with all arguments
python fetch_papers.py "$@"
