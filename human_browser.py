#!/usr/bin/env python3

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
import sys

def human_like_browser(target_website, session_duration=300, proxy_url=None, window_size_arg=None):
    """
    Browse a website like a human would with realistic behavior patterns
    
    Args:
        target_website (str): The website URL to browse
        session_duration (int): How long to browse in seconds (default: 5 minutes)
    """
    
    # Set up Chrome options for realistic browsing
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Run headless to avoid GUI issues
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--allow-running-insecure-content")
    chrome_options.add_argument("--disable-background-timer-throttling")
    chrome_options.add_argument("--disable-renderer-backgrounding")
    chrome_options.add_argument("--disable-backgrounding-occluded-windows")
    chrome_options.add_argument("--disable-ipc-flooding-protection")
    
    # Optional proxy support (HTTP/SOCKS). Expect values like:
    #   http://host:port
    #   socks5://host:port
    #   http://user:pass@host:port (if your proxy supports basic auth)
    if proxy_url:
        chrome_options.add_argument(f"--proxy-server={proxy_url}")

    # Use realistic user agents (desktop + mobile)
    user_agents = [
        # Chrome desktop
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        # Firefox desktop
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 13.5; rv:121.0) Gecko/20100101 Firefox/121.0",
        # Mobile
        "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
    ]

    # Random Accept-Language and platform
    languages = [
        "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "en-US,en;q=0.9,ru;q=0.8",
        "tr-TR,tr;q=0.9,en-US;q=0.8",
        "de-DE,de;q=0.9,en-US;q=0.8"
    ]
    chrome_options.add_argument(f"--lang={random.choice(['ru-RU','en-US','tr-TR','de-DE'])}")
    chosen_user_agent = random.choice(user_agents)
    chrome_options.add_argument(f"--user-agent={chosen_user_agent}")
    
    # Specify the path to chromedriver
    chromedriver_path = "/usr/bin/chromedriver"
    service = Service(executable_path=chromedriver_path)

    driver = None
    try:
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Remove webdriver property to avoid detection
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Randomize footprint: desktop/mobile sizes and device pixel ratio
        desktop_sizes = [
            (1920,1080),(1680,1050),(1600,900),(1536,864),(1440,900),(1366,768),(1280,800),(1280,720)
        ]
        mobile_sizes = [
            (414,896),(390,844),(393,873),(375,812),(360,780),(360,740),(412,915)
        ]
        is_mobile = random.random() < 0.3  # 30% of sessions emulate mobile
        chosen_size = None
        if window_size_arg:
            try:
                parts = str(window_size_arg).lower().replace("x", " ").split()
                if len(parts) == 2:
                    w = int(parts[0]); h = int(parts[1])
                    if w > 300 and h > 300:
                        chosen_size = (w, h)
            except Exception:
                chosen_size = None
        if not chosen_size:
            chosen_size = random.choice(mobile_sizes if is_mobile else desktop_sizes)
        width, height = chosen_size
        driver.set_window_size(width, height)

        # Random device pixel ratio
        dpr = round(random.uniform(1.0, 2.0 if not is_mobile else 3.0), 2)
        try:
            driver.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
                'width': width,
                'height': height,
                'deviceScaleFactor': dpr,
                'mobile': is_mobile
            })
            if is_mobile:
                driver.execute_cdp_cmd('Emulation.setTouchEmulationEnabled', {
                    'enabled': True,
                    'maxTouchPoints': 1
                })
        except Exception:
            pass
        
        print(f"Starting human-like browsing session for: {target_website}")
        if proxy_url:
            print(f"Using proxy: {proxy_url}")
        # Apply 20% variance to the session length for uniqueness
        variance_multiplier = random.uniform(0.8, 1.2)
        adjusted_session_duration = max(10, int(session_duration * variance_multiplier))
        print(f"Base session duration: {session_duration} seconds ({session_duration/60:.1f} minutes)")
        print(f"Adjusted session duration: {adjusted_session_duration} seconds ({adjusted_session_duration/60:.1f} minutes)")
        print(f"Window size: {width}x{height}, DPR={dpr}, mobile={is_mobile}")
        
        # Navigate to the target website
        print(f"Navigating to {target_website}...")
        driver.get(target_website)
        
        # Initial page load delay (humans don't act immediately)
        initial_delay = random.uniform(2, 5)
        print(f"Waiting {initial_delay:.1f}s for page to load...")
        time.sleep(initial_delay)
        
        def human_scroll():
            """Simulate human-like scrolling behavior"""
            scroll_actions = [
                lambda: driver.execute_script("window.scrollBy(0, arguments[0]);", random.randint(200, 800)),
                lambda: driver.execute_script("window.scrollBy(0, arguments[0]);", -random.randint(100, 400)),
                lambda: driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);"),
                lambda: driver.execute_script("window.scrollTo(0, 0);"),
            ]
            
            action = random.choice(scroll_actions)
            action()
            time.sleep(random.uniform(0.5, 2.0))
        
        def _visible_elements(tag_names, require_text=False, min_text_len=10):
            els = []
            try:
                for tag in tag_names:
                    for el in driver.find_elements(By.TAG_NAME, tag):
                        try:
                            if not el.is_displayed():
                                continue
                            if require_text:
                                txt = (el.text or "").strip()
                                if len(txt) < min_text_len:
                                    continue
                            els.append(el)
                        except Exception:
                            continue
            except Exception:
                pass
            return els

        def human_mouse_movement():
            """Simulate longer, sporadic mouse movement across texts and buttons."""
            try:
                path_length = random.randint(3, 6)
                clickable = _visible_elements(["a", "button"], require_text=False)
                texty = _visible_elements(["p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "span", "div"], require_text=True, min_text_len=12)
                candidates = clickable + texty
                random.shuffle(candidates)
                if not candidates:
                    # fallback light jitter
                    ActionChains(driver).move_by_offset(random.randint(-20, 20), random.randint(-20, 20)).perform()
                    time.sleep(random.uniform(0.2, 0.6))
                    return
                # Build a path of unique elements
                path = []
                for el in candidates:
                    try:
                        if el.is_displayed():
                            path.append(el)
                            if len(path) >= path_length:
                                break
                    except Exception:
                        continue
                # Smooth glide helper
                def _glide_to_element(el):
                    try:
                        driver.execute_script("arguments[0].scrollIntoView({behavior:'instant', block:'center'});", el)
                        rect = driver.execute_script("const r=arguments[0].getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};", el)
                        target_x = int(rect['x'] + random.randint(-5,5))
                        target_y = int(rect['y'] + random.randint(-4,4))
                        steps = random.randint(15, 35)
                        # initialize pointer near current location
                        ActionChains(driver).move_by_offset(1,1).perform()
                        dx_total = target_x
                        dy_total = target_y
                        step_x = int(dx_total/steps) if steps else dx_total
                        step_y = int(dy_total/steps) if steps else dy_total
                        for i in range(steps):
                            jitter_x = random.randint(-1,2)
                            jitter_y = random.randint(-1,2)
                            ActionChains(driver).move_by_offset(step_x + jitter_x, step_y + jitter_y).pause(random.uniform(0.02,0.06)).perform()
                    except Exception:
                        pass

                # Traverse the path
                for el in path:
                    try:
                        _glide_to_element(el)
                        time.sleep(random.uniform(0.2, 0.7))
                        # Jitter within element area
                        for _ in range(random.randint(2, 5)):
                            dx = random.randint(-15, 15)
                            dy = random.randint(-10, 10)
                            ActionChains(driver).move_by_offset(dx, dy).pause(random.uniform(0.05, 0.2)).perform()
                        # Occasional small hover pause
                        if random.random() < 0.3:
                            time.sleep(random.uniform(0.4, 1.0))
                    except Exception:
                        continue
            except Exception as e:
                print(f"Mouse movement failed: {e}")

        def select_some_text():
            """Select text by click-drag across a visible paragraph-like element."""
            try:
                texts = _visible_elements(["p","li","div","span"], require_text=True, min_text_len=30)
                if not texts:
                    return
                el = random.choice(texts)
                driver.execute_script("arguments[0].scrollIntoView({behavior:'instant', block:'center'});", el)
                rect = driver.execute_script("const r=arguments[0].getBoundingClientRect();return {x:r.left+5,y:r.top+5,w:r.width,h:r.height};", el)
                start_dx = int(rect['x']) + random.randint(0, 20)
                start_dy = int(rect['y']) + random.randint(0, 10)
                ActionChains(driver).move_by_offset(start_dx, start_dy).pause(0.1).click_and_hold().perform()
                # drag to the right/down to select text
                drag_steps = random.randint(10, 25)
                for _ in range(drag_steps):
                    ActionChains(driver).move_by_offset(random.randint(5,15), random.randint(-1,3)).pause(0.03).perform()
                ActionChains(driver).release().perform()
                time.sleep(random.uniform(0.2, 0.6))
            except Exception as e:
                print(f"Text selection failed: {e}")
        
        def click_random_link():
            """Click on random links occasionally"""
            try:
                links = driver.find_elements(By.TAG_NAME, "a")
                clickable_links = [link for link in links if link.is_displayed() and link.get_attribute("href")]
                
                if clickable_links:
                    link = random.choice(clickable_links)
                    href = link.get_attribute("href")
                    
                    # Avoid external links and certain file types
                    if (target_website.replace("https://", "").replace("http://", "").split("/")[0] in href and 
                        not any(ext in href.lower() for ext in ['.pdf', '.doc', '.zip', '.exe', '.dmg'])):
                        
                        print(f"Clicking link: {href}")
                        driver.execute_script("arguments[0].click();", link)
                        time.sleep(random.uniform(3, 8))  # Time to "read" the new page
                        return True
            except Exception as e:
                print(f"Link clicking failed: {e}")
            return False
        
        def handle_popups():
            """Handle common popups and overlays"""
            try:
                # Common close button selectors
                close_selectors = [
                    "//button[contains(text(), '×')]",
                    "//button[contains(text(), 'Close')]",
                    "//button[contains(text(), 'close')]",
                    "//button[contains(@class, 'close')]",
                    "//div[contains(@class, 'close')]//button",
                    "//*[contains(@aria-label, 'close')]",
                    "//button[contains(text(), 'Accept')]",
                    "//button[contains(text(), 'OK')]",
                    "//button[contains(text(), 'Got it')]"
                ]
                
                for selector in close_selectors:
                    try:
                        element = WebDriverWait(driver, 1).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        element.click()
                        print("Closed popup/overlay")
                        time.sleep(random.uniform(0.5, 1.5))
                        break
                    except:
                        continue
            except Exception as e:
                print(f"Popup handling failed: {e}")
        
        def simulate_reading():
            """Simulate reading behavior with pauses"""
            reading_time = random.uniform(5, 15)
            print(f"Simulating reading for {reading_time:.1f}s...")
            time.sleep(reading_time)
        
        # Prepare proof screenshot pathing
        def _domain_only(url: str) -> str:
            return url.replace("https://", "").replace("http://", "").split("/")[0]
        proof_root = "/var/www/proof"
        site_folder = _domain_only(target_website)
        try:
            import os as _os
            _os.makedirs(f"{proof_root}/{site_folder}", exist_ok=True)
        except Exception:
            pass
        screenshot_path = None

        # Main browsing loop
        start_time = time.time()
        action_count = 0
        click_count = 0
        scroll_count = 0
        
        while (time.time() - start_time) < adjusted_session_duration:
            try:
                # Handle any popups first
                handle_popups()
                
                # Choose a random human-like action with jittered weights per iteration
                actions = [
                    ("scroll", human_scroll, 0.30 * random.uniform(0.8, 1.2)),
                    ("mouse_move", human_mouse_movement, 0.30 * random.uniform(0.8, 1.2)),
                    ("click_link", click_random_link, 0.18 * random.uniform(0.8, 1.2)),
                    ("select_text", select_some_text, 0.12 * random.uniform(0.8, 1.2)),
                    ("read", simulate_reading, 0.10 * random.uniform(0.8, 1.2))
                ]
                action_name, action_func, _ = random.choices(actions, weights=[a[2] for a in actions])[0]
                
                print(f"Action {action_count + 1}: {action_name}")
                
                if action_name == "click_link":
                    if action_func():  # If link was clicked successfully
                        click_count += 1
                        # Spend some time on the new page
                        time.sleep(random.uniform(10, 30))
                        
                        # Sometimes go back
                        if random.random() < 0.6:
                            print("Going back to previous page...")
                            driver.back()
                            time.sleep(random.uniform(2, 5))
                else:
                    if action_name == "scroll":
                        scroll_count += 1
                    action_func()
                
                action_count += 1
                
                # Random pause between actions (humans don't act constantly)
                pause = random.uniform(0.8, 5.5)
                time.sleep(pause)
                
                # Mid-session screenshot once
                if not screenshot_path and (time.time() - start_time) > (adjusted_session_duration * 0.5):
                    try:
                        ts = time.strftime("%d-%m-%Y-%H.%M.%S")
                        screenshot_path = f"{proof_root}/{site_folder}/{ts}.jpg"
                        driver.save_screenshot(screenshot_path)
                        print(f"SCREENSHOT {screenshot_path}")
                    except Exception as e:
                        print(f"Screenshot failed: {e}")

                # Occasionally take longer breaks
                if random.random() < 0.12:  # ~12% chance
                    break_time = random.uniform(8, 35)
                    print(f"Taking a longer break for {break_time:.1f}s...")
                    time.sleep(break_time)
                
                # Check if we're still on the right domain
                current_url = driver.current_url
                target_domain = target_website.replace("https://", "").replace("http://", "").split("/")[0]
                
                if target_domain not in current_url:
                    print(f"Navigated away from target site. Returning to {target_website}")
                    driver.get(target_website)
                    time.sleep(random.uniform(3, 6))
                
            except Exception as e:
                print(f"Error during browsing action: {e}")
                time.sleep(random.uniform(2, 5))
        
        elapsed_time = time.time() - start_time
        print(f"Browsing session completed!")
        print(f"Total time: {elapsed_time:.1f}s ({elapsed_time/60:.1f} minutes)")
        print(f"Total actions performed: {action_count}")
        print(f"Final URL: {driver.current_url}")
        try:
            import json as _json
            metrics = {
                "elapsed_seconds": round(elapsed_time, 2),
                "actions": int(action_count),
                "clicks": int(click_count),
                "scrolls": int(scroll_count),
                "final_url": driver.current_url,
                "window_size": f"{width}x{height}",
                "screenshot_path": screenshot_path,
            }
            print("METRICS " + _json.dumps(metrics, ensure_ascii=False))
        except Exception:
            pass
        
    except Exception as e:
        print(f"CRITICAL ERROR in human_like_browser: {e}")
    finally:
        if driver:
            print("Closing browser...")
            driver.quit()
        
        # Browser cleanup completed

def main():
    """Main function to handle command line arguments"""
    if len(sys.argv) < 2:
        print("Usage: python3 human_browser.py <website_url> [duration_in_seconds] [proxy_url] [WIDTHxHEIGHT]")
        print("Examples:")
        print("  python3 human_browser.py https://example.com 300")
        print("  python3 human_browser.py https://example.com 300 http://127.0.0.1:8888")
        print("  python3 human_browser.py https://example.com 300 socks5://127.0.0.1:9050 1366x768")
        sys.exit(1)
    
    target_website = sys.argv[1]
    
    # Add protocol if missing
    if not target_website.startswith(('http://', 'https://')):
        target_website = 'https://' + target_website
    
    # Get duration from command line or use default
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 300

    # Optional proxy URL from CLI arg or environment variable PROXY
    proxy_url = None
    if len(sys.argv) > 3 and sys.argv[3].strip():
        proxy_url = sys.argv[3].strip()
    else:
        try:
            import os
            proxy_url = os.environ.get('PROXY')
        except Exception:
            proxy_url = None

    # Optional window size from CLI arg or environment variable WINDOW_SIZE
    window_size_arg = None
    if len(sys.argv) > 4 and sys.argv[4].strip():
        window_size_arg = sys.argv[4].strip()
    else:
        try:
            import os
            window_size_arg = os.environ.get('WINDOW_SIZE')
        except Exception:
            window_size_arg = None
    
    print(f"Target Website: {target_website}")
    print(f"Session Duration: {duration} seconds")
    print("-" * 50)
    
    human_like_browser(target_website, duration, proxy_url, window_size_arg)

if __name__ == "__main__":
    main()
