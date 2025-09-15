#!/usr/bin/env python3
"""
Run multiple browser sessions with different proxy configurations
This simulates Docker-like isolation without the overhead
"""

import os
import sys
import subprocess
import random
import time
import threading
import json
from datetime import datetime

def load_proxy_list():
    """Load proxy list from file"""
    try:
        with open('/var/www/proxies.txt', 'r') as f:
            proxies = [line.strip() for line in f if line.strip()]
        return proxies
    except FileNotFoundError:
        return []

def load_sizes():
    """Load window sizes from file"""
    try:
        with open('/var/www/sizes.txt', 'r') as f:
            sizes = [line.strip() for line in f if line.strip()]
        return sizes
    except FileNotFoundError:
        return ["1920x1080", "1366x768", "1280x720"]

def run_session(session_id, url, proxy_url=None, profile="speed_reader", duration=300):
    """Run a single browser session"""
    print(f"🚀 Starting session {session_id}...")
    
    # Set up environment
    env = os.environ.copy()
    if proxy_url:
        env['HTTP_PROXY'] = proxy_url
        env['HTTPS_PROXY'] = proxy_url
        env['http_proxy'] = proxy_url
        env['https_proxy'] = proxy_url
        print(f"  📍 Session {session_id} using proxy: {proxy_url[:50]}...")
    else:
        print(f"  📍 Session {session_id} using direct connection")
    
    # Build command
    cmd = [
        "python3", "/var/www/human_browser.py", url,
        "--headless", "--profile", profile, "--duration", str(duration)
    ]
    
    # Add random window size
    sizes = load_sizes()
    if sizes:
        size = random.choice(sizes)
        cmd.extend(["--window-size", size])
        print(f"  🖥️  Session {session_id} window size: {size}")
    
    start_time = time.time()
    
    try:
        # Run the session
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=duration*2)
        
        elapsed = time.time() - start_time
        
        if result.returncode == 0:
            print(f"  ✅ Session {session_id} completed in {elapsed:.1f}s")
            # Extract metrics
            for line in result.stdout.splitlines():
                if line.startswith("METRICS "):
                    try:
                        metrics = json.loads(line[len("METRICS "):])
                        print(f"  📊 Session {session_id} metrics: {metrics.get('actions', 0)} actions, {metrics.get('clicks', 0)} clicks")
                    except:
                        pass
        else:
            print(f"  ❌ Session {session_id} failed with return code {result.returncode}")
            if result.stderr:
                print(f"  🔍 Error: {result.stderr[:200]}...")
                
    except subprocess.TimeoutExpired:
        print(f"  ⏰ Session {session_id} timed out after {duration*2}s")
    except Exception as e:
        print(f"  💥 Session {session_id} crashed: {e}")

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python3 run_multiple_sessions.py <url> [num_sessions] [duration]")
        sys.exit(1)
    
    url = sys.argv[1]
    num_sessions = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    
    print(f"🎯 Target URL: {url}")
    print(f"🔢 Number of sessions: {num_sessions}")
    print(f"⏱️  Duration per session: {duration}s")
    print("-" * 60)
    
    # Load proxies
    proxies = load_proxy_list()
    profiles = ["speed_reader", "researcher", "buyer"]
    
    # Create threads for parallel execution
    threads = []
    
    for i in range(num_sessions):
        # Select proxy (some sessions with proxy, some without)
        proxy_url = None
        if proxies and i < len(proxies):
            proxy_url = proxies[i]
        elif proxies and i >= len(proxies):
            # Cycle through proxies if we have more sessions than proxies
            proxy_url = proxies[i % len(proxies)]
        
        # Select profile
        profile = profiles[i % len(profiles)]
        
        # Create and start thread
        thread = threading.Thread(
            target=run_session,
            args=(i+1, url, proxy_url, profile, duration)
        )
        thread.daemon = True
        thread.start()
        threads.append(thread)
        
        # Small delay between starting sessions
        time.sleep(2)
    
    # Wait for all sessions to complete
    print(f"\n⏳ Waiting for {num_sessions} sessions to complete...")
    for i, thread in enumerate(threads):
        thread.join()
        print(f"✅ Session {i+1} finished")
    
    print(f"\n🎉 All {num_sessions} sessions completed!")

if __name__ == "__main__":
    main()

