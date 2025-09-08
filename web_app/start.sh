#!/bin/bash

# Kill any existing processes
pkill -f "python.*wsgi.py" 2>/dev/null
pkill -f "python.*app.py" 2>/dev/null

# Wait a moment for processes to fully terminate
sleep 2

# Start the application
cd /Users/billwang/TurabianCheck/web_app
export FLASK_ENV=development
export PORT=8000
export PYTHONPATH=/Users/billwang/TurabianCheck:/Users/billwang/TurabianCheck/venv/lib/python3.13/site-packages

/Users/billwang/TurabianCheck/venv/bin/python app.py