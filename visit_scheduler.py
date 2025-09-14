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

def run_visit(url: str, use_proxy: bool, search_term: str = None, retry_count: int = 0):
    size = pick_random_line(SIZES_FILE)
    proxy = pick_random_line(PROXIES_FILE) if use_proxy else ""
    duration = DEFAULT_DURATION

    cmd = [
        "python3", "/var/www/human_browser.py", url, str(duration)
    ]
    if proxy:
        cmd.append(proxy)
    if size:
        if not proxy:
            cmd.append("")
        cmd.append(size)

    start = time.time()
    error_type = None
    try:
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

    with open(site_log_path, "a", encoding="utf-8") as f:
        line = f"{ts} session with proxy={proxy_used} size={size_used} took {elapsed}s, clicks={clicks}, scrolls={scrolls}, final={final_url}"
        if screenshot_url:
            line += f" screenshot={screenshot_url}"
        f.write(line + "\n")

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
            for t in times:
                if t in completed:
                    continue
                scheduled = datetime.fromisoformat(t)
                # Run if time passed within a 5-minute window
                if now >= scheduled and (now - scheduled) < timedelta(minutes=5):
                    # Fire off a visit in a thread to avoid blocking
                    threading.Thread(target=run_visit, args=(url, info.get("use_proxy", False), info.get("search_term")), daemon=True).start()
                    info.setdefault("completed", []).append(t)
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


