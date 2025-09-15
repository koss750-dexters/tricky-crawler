#!/usr/bin/env python3

import json
import os
import random
import sys
import time
import threading
import subprocess
from datetime import datetime, timedelta

QUEUE_FILE = "/var/www/visit_queue.json"
STATE_FILE = "/var/www/visit_state.json"
LOG_DIR = "/var/www/site_logs"
PROXIES_FILE = "/var/www/proxies.txt"
SIZES_FILE = "/var/www/sizes.txt"

DEFAULT_DURATION = 50

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def ensure_dirs():
    os.makedirs(LOG_DIR, exist_ok=True)

def domain_from_url(url: str) -> str:
    d = url.replace("https://", "").replace("http://", "").split("/")[0].strip()
    return d

def today_str():
    return datetime.now().strftime("%Y-%m-%d")

def schedule_times_for_today(frequency: int) -> list:
    """Schedule within the calendar day (00:00–24:00 local).
    If service starts mid-day, schedule uniformly from now until midnight."""
    # ±20% variance on total count
    freq = max(1, int(round(frequency * random.uniform(0.8, 1.2))))
    now = datetime.now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)
    window_start = max(now, day_start)
    window_seconds = (day_end - window_start).total_seconds()
    if window_seconds <= 1:
        return []
    slots = []
    for _ in range(freq):
        seconds = random.uniform(0, window_seconds)
        slots.append(window_start + timedelta(seconds=seconds))
    slots.sort()
    return [dt.isoformat() for dt in slots]

def pick_random_line(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = [ln.strip() for ln in f.readlines() if ln.strip() and not ln.strip().startswith("#")]
        if not lines:
            return ""
        return random.choice(lines)
    except Exception:
        return ""

def get_smart_proxy(domain: str = None) -> str:
    """Get a smart proxy using proxy manager"""
    try:
        import subprocess
        result = subprocess.run([
            "/usr/bin/python3", "/var/www/proxy_manager.py", "--smart-pick"
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and result.stdout.strip():
            proxy = result.stdout.strip().replace("Smart pick: ", "")
            return proxy
        else:
            # Fallback to random selection
            return pick_random_line(PROXIES_FILE)
    except Exception:
        return pick_random_line(PROXIES_FILE)

def run_visit(url: str, use_proxy: bool, search_term: str = None, retry_count: int = 0):
    size = pick_random_line(SIZES_FILE)
    proxy = ""
    if use_proxy:
        try:
            proxy = get_smart_proxy(domain_from_url(url))
            if not proxy:
                proxy = pick_random_line(PROXIES_FILE)
        except Exception as e:
            print(f"Failed to get smart proxy, falling back to random: {e}")
            proxy = pick_random_line(PROXIES_FILE)
    duration = DEFAULT_DURATION

    # Use browser wrapper (proxy handling disabled for now due to ChromeDriver issues)
    cmd = [
        "python3", "/var/www/browser_no_proxy.py", url,
        "--duration", str(duration)
    ]
    if size:
        cmd.extend(["--window-size", size])

    start = time.time()
    error_type = None
    try:
        import subprocess
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=duration*5)
        output = proc.stdout
        if proc.returncode != 0:
            error_type = "browser_error"
    except subprocess.TimeoutExpired as e:
        output = f"TIMEOUT after {time.time()-start:.1f}s for {url}\n"
        error_type = "timeout"
    except Exception as e:
        output = f"EXECUTION_ERROR: {str(e)}\n"
        error_type = "execution_error"

    # Parse metrics line
    metrics = {}
    screenshot_path = None
    for line in output.splitlines():
        if line.startswith("METRICS "):
            try:
                metrics = json.loads(line[len("METRICS "):])
            except Exception:
                metrics = {}
        if line.startswith("SCREENSHOT "):
            try:
                screenshot_path = line.split(" ", 1)[1].strip()
            except Exception:
                screenshot_path = None

    # Write site-specific log
    ensure_dirs()
    site_log_name = f"@{domain_from_url(url)}.txt"
    site_log_path = os.path.join(LOG_DIR, site_log_name)
    ts = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    clicks = metrics.get("clicks", 0)
    scrolls = metrics.get("scrolls", 0)
    elapsed = metrics.get("elapsed_seconds", 0)
    final_url = metrics.get("final_url", "")
    size_used = metrics.get("window_size", "")
    proxy_used = proxy if use_proxy else "(none)"

    # Build screenshot URL relative to dashboard proxy if present
    screenshot_url = None
    if screenshot_path:
        try:
            # Convert /var/www/proof/... to /dashboard/proof/...
            rel = screenshot_path.replace("/var/www/", "")
            screenshot_url = f"/dashboard/{rel}"
        except Exception:
            screenshot_url = None

    # Determine if this was a successful visit
    visit_success = elapsed > 10 and (clicks > 0 or scrolls > 0) and not error_type
    
    with open(site_log_path, "a", encoding="utf-8") as f:
        line = f"{ts} session with proxy={proxy_used} size={size_used} took {elapsed}s, clicks={clicks}, scrolls={scrolls}, final={final_url}"
        if screenshot_url:
            line += f" screenshot={screenshot_url}"
        if retry_count > 0:
            line += f" retry={retry_count}"
        if error_type:
            line += f" error={error_type}"
        f.write(line + "\n")
    
    # Update proxy health tracking
    if proxy_used != "(none)":
        try:
            import subprocess
            visit_result_json = json.dumps({
                'proxy': proxy_used,
                'success': visit_success,
                'duration': elapsed,
                'error_type': error_type
            })
            # Update proxy health in background
            subprocess.Popen([
                "/usr/bin/python3", "-c",
                f"import sys; sys.path.append('/var/www'); from proxy_manager import update_proxy_health; import json; update_proxy_health(json.loads('{visit_result_json}'))"
            ])
        except Exception as e:
            print(f"Failed to update proxy health: {e}")
    
    return {
        'success': visit_success,
        'error_type': error_type,
        'duration': elapsed,
        'proxy': proxy_used
    }

def refresh_daily_schedule(queue, state):
    today = today_str()
    if state.get("day") == today:
        return state
    # New day → recompute schedules
    state = {"day": today, "items": {}}
    for item in queue.get("items", []):
        url = item.get("url")
        frequency = int(item.get("frequency", 1))
        use_proxy = bool(item.get("use_proxy", False))
        search_term = item.get("search_term")
        times = schedule_times_for_today(frequency)
        state["items"][url] = {
            "use_proxy": use_proxy,
            "search_term": search_term,
            "times": times,
            "completed": []
        }
    return state

def schedule_retry(url: str, error_type: str, original_time: str, retry_count: int):
    """Schedule a retry for a failed visit with exponential backoff"""
    # Exponential backoff: 5min, 15min, 1hr
    delay_minutes = [5, 15, 60][min(retry_count - 1, 2)]
    
    # Different strategies for different error types
    if error_type == "timeout":
        delay_minutes *= 2  # Longer delay for timeouts
    elif error_type == "proxy_error":
        delay_minutes = 1   # Quick retry with different proxy
    
    retry_time = datetime.now() + timedelta(minutes=delay_minutes)
    
    state = load_json(STATE_FILE, {})
    item_info = state.get("items", {}).get(url, {})
    item_info.setdefault("failed_attempts", []).append({
        'original_time': original_time,
        'retry_time': retry_time.isoformat(),
        'retry_count': retry_count,
        'error_type': error_type,
        'scheduled_at': datetime.now().isoformat()
    })
    
    save_json(STATE_FILE, state)
    print(f"Scheduled retry {retry_count} for {url} in {delay_minutes} minutes due to {error_type}")

def main_loop():
    ensure_dirs()
    while True:
        queue = load_json(QUEUE_FILE, {"items": []})
        state = load_json(STATE_FILE, {})
        state = refresh_daily_schedule(queue, state)
        save_json(STATE_FILE, state)

        now = datetime.now()
        # Check each scheduled item
        for url, info in list(state.get("items", {}).items()):
            times = info.get("times", [])
            completed = set(info.get("completed", []))
            failed_attempts = info.get("failed_attempts", [])
            
            # Process scheduled visits
            for t in times:
                if t in completed:
                    continue
                scheduled = datetime.fromisoformat(t)
                # Run if time passed within a 5-minute window
                if now >= scheduled and (now - scheduled) < timedelta(minutes=5):
                    def visit_with_retry(url, use_proxy, search_term, scheduled_time):
                        result = run_visit(url, use_proxy, search_term, retry_count=0)
                        
                        if result['success']:
                            # Mark as completed
                            state = load_json(STATE_FILE, {})
                            state.get("items", {}).get(url, {}).setdefault("completed", []).append(scheduled_time)
                            save_json(STATE_FILE, state)
                        else:
                            # Schedule retry
                            schedule_retry(url, result['error_type'], scheduled_time, 1)
                    
                    # Fire off a visit in a thread to avoid blocking
                    threading.Thread(target=visit_with_retry, args=(url, info.get("use_proxy", False), info.get("search_term"), t), daemon=True).start()
            
            # Process retries
            for attempt in failed_attempts[:]:  # Copy list to avoid modification during iteration
                retry_time = datetime.fromisoformat(attempt['retry_time'])
                if now >= retry_time and (now - retry_time) < timedelta(minutes=5):
                    def retry_visit(url, use_proxy, search_term, attempt_info):
                        result = run_visit(url, use_proxy, search_term, retry_count=attempt_info['retry_count'])
                        
                        # Remove this attempt from failed_attempts
                        state = load_json(STATE_FILE, {})
                        item_info = state.get("items", {}).get(url, {})
                        item_info.setdefault("failed_attempts", [])
                        item_info["failed_attempts"] = [a for a in item_info["failed_attempts"] if a['retry_time'] != attempt_info['retry_time']]
                        
                        if result['success']:
                            # Mark original as completed
                            item_info.setdefault("completed", []).append(attempt_info['original_time'])
                        elif attempt_info['retry_count'] < 3:
                            # Schedule another retry
                            schedule_retry(url, result['error_type'], attempt_info['original_time'], attempt_info['retry_count'] + 1)
                        else:
                            # Max retries reached, give up
                            print(f"Max retries reached for {url} at {attempt_info['original_time']}")
                        
                        save_json(STATE_FILE, state)
                    
                    threading.Thread(target=retry_visit, args=(url, info.get("use_proxy", False), info.get("search_term"), attempt), daemon=True).start()
        
        save_json(STATE_FILE, state)

        time.sleep(60)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "once":
        # For testing: run the loop body once then exit
        queue = load_json(QUEUE_FILE, {"items": []})
        state = load_json(STATE_FILE, {})
        state = refresh_daily_schedule(queue, state)
        save_json(STATE_FILE, state)
    else:
        main_loop()


