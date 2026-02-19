#!/bin/bash
# Start script for evolve-skill container
# Runs both the dashboard and main loop

set -e

# Start dashboard in background
python -m uvicorn dashboard.main:app --host 0.0.0.0 --port 8000 &
DASHBOARD_PID=$!

# Give dashboard time to start
sleep 2

# Start main loop in foreground
python main.py

# If main.py exits, wait for dashboard
wait $DASHBOARD_PID
