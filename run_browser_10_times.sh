#!/bin/bash

# Script to run the human browser 10 times with random delays between runs
# Usage: ./run_browser_10_times.sh <website_url> [duration_per_session]

if [ $# -lt 1 ]; then
    echo "Usage: $0 <website_url> [duration_per_session_in_seconds]"
    echo "Example: $0 https://example.com 300"
    exit 1
fi

WEBSITE="$1"
DURATION="${2:-300}"  # Default to 300 seconds (5 minutes) if not specified

echo "=========================================="
echo "Starting 10 human-like browsing sessions"
echo "Website: $WEBSITE"
echo "Duration per session: $DURATION seconds"
echo "=========================================="

for i in {1..10}; do
    echo ""
    echo "🚀 Starting browsing session $i/10 at $(date)"
    echo "----------------------------------------"
    
    # Run the human browser script
    python3 /var/www/human_browser.py "$WEBSITE" "$DURATION"
    
    echo "✅ Session $i completed at $(date)"
    
    # Add random delay between sessions (30 seconds to 2 minutes)
    if [ $i -lt 10 ]; then
        DELAY=$((30 + RANDOM % 90))  # Random delay between 30-120 seconds
        echo "⏳ Waiting ${DELAY} seconds before next session..."
        sleep $DELAY
    fi
done

echo ""
echo "🎉 All 10 browsing sessions completed at $(date)"
echo "=========================================="


