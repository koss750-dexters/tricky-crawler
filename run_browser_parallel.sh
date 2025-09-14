#!/bin/bash

# Run multiple human_browser sessions in parallel
# Usage:
#   ./run_browser_parallel.sh <website_url> <concurrency> [duration] [proxies_file] [sizes_file]
#
# - website_url: The target website
# - concurrency: Number of parallel sessions to launch
# - duration (optional): Session duration in seconds (default 300)
# - proxies_file (optional): Path to a file with one proxy per line
#   Supported formats per line: http://host:port, socks5://host:port, http://user:pass@host:port

set -euo pipefail

if [ $# -lt 2 ]; then
  echo "Usage: $0 <website_url> <concurrency> [duration_seconds] [proxies_file] [sizes_file]"
  echo "Example: $0 https://example.com 10 120 proxies.txt sizes.txt"
  exit 1
fi

WEBSITE="$1"
CONCURRENCY="$2"
DURATION="${3:-300}"
PROXIES_FILE="${4:-}"
SIZES_FILE="${5:-}"

echo "=========================================="
echo "Starting $CONCURRENCY parallel sessions"
echo "Website: $WEBSITE"
echo "Duration: $DURATION seconds"
if [ -n "$PROXIES_FILE" ]; then
  echo "Using proxies list: $PROXIES_FILE"
fi
if [ -n "$SIZES_FILE" ]; then
  echo "Using sizes list: $SIZES_FILE"
fi
echo "=========================================="

pids=()

get_proxy() {
  local idx=$1
  if [ -n "$PROXIES_FILE" ] && [ -f "$PROXIES_FILE" ]; then
    local total
    total=$(wc -l < "$PROXIES_FILE")
    if [ "$total" -gt 0 ]; then
      local line=$(( (idx % total) + 1 ))
      sed -n "${line}p" "$PROXIES_FILE" | tr -d '\r' | xargs
      return 0
    fi
  fi
  echo ""  # No proxy
}

get_size() {
  local idx=$1
  if [ -n "$SIZES_FILE" ] && [ -f "$SIZES_FILE" ]; then
    local total
    total=$(wc -l < "$SIZES_FILE")
    if [ "$total" -gt 0 ]; then
      local line=$(( (idx % total) + 1 ))
      sed -n "${line}p" "$SIZES_FILE" | tr -d '\r' | xargs
      return 0
    fi
  fi
  echo ""  # Let script choose randomly
}

for i in $(seq 1 "$CONCURRENCY"); do
  PROXY=$(get_proxy $((i-1)))
  SIZE=$(get_size $((i-1)))
  echo "Launching session $i/$CONCURRENCY at $(date) ${PROXY:+with proxy $PROXY} ${SIZE:+and size $SIZE}"
  if [ -n "$PROXY" ]; then
    if [ -n "$SIZE" ]; then
      ( python3 /var/www/human_browser.py "$WEBSITE" "$DURATION" "$PROXY" "$SIZE" ) &
    else
      ( python3 /var/www/human_browser.py "$WEBSITE" "$DURATION" "$PROXY" ) &
    fi
  else
    if [ -n "$SIZE" ]; then
      ( python3 /var/www/human_browser.py "$WEBSITE" "$DURATION" "" "$SIZE" ) &
    else
      ( python3 /var/www/human_browser.py "$WEBSITE" "$DURATION" ) &
    fi
  fi
  pids+=($!)
  # small stagger to avoid identical fingerprints
  sleep 0.7
done

echo "Waiting for all sessions to complete..."
fail=0
for pid in "${pids[@]}"; do
  if ! wait "$pid"; then
    fail=$((fail+1))
  fi
done

if [ "$fail" -gt 0 ]; then
  echo "Completed with $fail failures"
  exit 1
fi

echo "All sessions completed successfully at $(date)"


