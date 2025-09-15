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

try:
    from seleniumwire import webdriver as wire_webdriver
    WIRE_AVAILABLE = True
except ImportError:
    WIRE_AVAILABLE = False

# Optional OxyMouse import for human-like cursor paths
try:
    from oxymouse import OxyMouse  # type: ignore
    OXYMOUSE_AVAILABLE = True
except Exception:
    OXYMOUSE_AVAILABLE = False

def load_behavioral_profile(profile_name=None):
    """Load a behavioral profile or return default"""
    if not profile_name:
        profiles = ["speed_reader", "researcher", "casual_browser", "buyer", "mobile_scroller"]
        profile_name = random.choice(profiles)
    
    try:
        import os
        profile_path = f"/var/www/profiles/{profile_name}.json"
        if os.path.exists(profile_path):
            import json
            with open(profile_path, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    
    # Default profile if loading fails
    return {
        "profile_name": "default",
        "read_speed_multiplier": 1.0,
        "scroll_aggression": 0.6,
        "mouse_speed_multiplier": 1.0,
        "link_click_probability": 0.25,
        "text_selection_probability": 0.1,
        "session_duration_multiplier": 1.0,
        "action_weights": {
            "scroll": 0.35,
            "mouse_move": 0.3,
            "click_link": 0.2,
            "select_text": 0.1,
            "read": 0.05
        },
        "interests": [],
        "scroll_patterns": ["natural"],
        "reading_behavior": "normal"
    }

def human_like_browser(target_website, session_duration=300, proxy_url=None, window_size_arg=None, profile_name=None):
    """
    Browse a website like a human would with realistic behavior patterns
    
    Args:
        target_website (str): The website URL to browse
        session_duration (int): How long to browse in seconds (default: 5 minutes)
        profile_name (str): Optional behavioral profile to use
    """
    
    # Load behavioral profile
    profile = load_behavioral_profile(profile_name)
    print(f"Using behavioral profile: {profile['profile_name']}")
    
    # Check for returning visitor behavior
    try:
        import subprocess
        result = subprocess.run([
            "/usr/bin/python3", "/var/www/session_memory.py", "--test-returning", target_website
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and result.stdout.strip():
            import json
            returning_behavior = json.loads(result.stdout.strip().split('\n')[-1])
        else:
            returning_behavior = {'is_returning': False}
    except Exception:
        returning_behavior = {'is_returning': False}
    
    if returning_behavior['is_returning']:
        print(f"Returning visitor (visit #{returning_behavior['visit_count']}) - adjusting behavior")
    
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
    
    # Proxy configuration will be handled by selenium-wire or Chrome args
    # Check if proxy is set via environment variables (system-level proxy)
    import os
    env_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
    
    if proxy_url and not WIRE_AVAILABLE and not env_proxy:
        # Fallback to Chrome proxy args if selenium-wire not available and no env proxy
        chrome_options.add_argument(f"--proxy-server={proxy_url}")
        chrome_options.add_argument("--proxy-bypass-list=<-loopback>")
        chrome_options.add_argument("--ignore-certificate-errors")
        chrome_options.add_argument("--ignore-ssl-errors")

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
        # Check if proxy is set via environment variables (system-level proxy)
        import os
        env_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
        
        if env_proxy:
            print(f"Using system-level proxy via environment: {env_proxy}")
            # Add proxy bypass for localhost to avoid ChromeDriver issues
            chrome_options.add_argument("--proxy-bypass-list=<-loopback>")
            chrome_options.add_argument("--ignore-certificate-errors")
            chrome_options.add_argument("--ignore-ssl-errors")
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
        elif proxy_url and WIRE_AVAILABLE:
            print(f"Using selenium-wire for proxy: {proxy_url}")
            
            # Configure seleniumwire proxy options
            wire_options = {
                'proxy': {
                    'http': proxy_url,
                    'https': proxy_url,
                }
            }
            
            driver = wire_webdriver.Chrome(
                service=service, 
                options=chrome_options,
                seleniumwire_options=wire_options
            )
            print(f"Selenium-wire driver created with proxy authentication")
            
        else:
            # Use standard selenium
            if proxy_url:
                print(f"Using standard selenium with proxy: {proxy_url}")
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
        # Apply profile-based duration adjustment + returning visitor + 20% variance
        profile_multiplier = profile.get('session_duration_multiplier', 1.0)
        returning_multiplier = returning_behavior.get('session_duration_multiplier', 1.0) if returning_behavior['is_returning'] else 1.0
        variance_multiplier = random.uniform(0.8, 1.2)
        adjusted_session_duration = max(10, int(session_duration * profile_multiplier * returning_multiplier * variance_multiplier))
        print(f"Base session duration: {session_duration} seconds ({session_duration/60:.1f} minutes)")
        print(f"Final adjusted duration: {adjusted_session_duration} seconds ({adjusted_session_duration/60:.1f} minutes)")
        print(f"Window size: {width}x{height}, DPR={dpr}, mobile={is_mobile}")
        
        # Navigate to the target website (or directly to a known page for returning visitors)
        start_url = target_website
        if returning_behavior['is_returning']:
            skip_homepage = random.random() < returning_behavior.get('skip_homepage_probability', 0)
            direct_urls = returning_behavior.get('direct_navigation_urls', [])
            
            if skip_homepage and direct_urls:
                start_url = random.choice(direct_urls)
                print(f"Returning visitor: navigating directly to {start_url}")
            else:
                print(f"Returning visitor: starting at homepage {start_url}")
        else:
            print(f"New visitor: navigating to {start_url}")
        
        driver.get(start_url)
        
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
                        # initialize pointer near current location
                        ActionChains(driver).move_by_offset(1,1).perform()

                        if OXYMOUSE_AVAILABLE:
                            try:
                                # Generate a human-like path and scale it to our target delta
                                mouse = OxyMouse(algorithm="perlin")
                                raw_points = mouse.generate_coordinates()
                                if raw_points:
                                    # Sum the path to get its extent
                                    src_dx = sum(p[0] for p in raw_points)
                                    src_dy = sum(p[1] for p in raw_points)
                                    # Avoid division by zero; if tiny, fallback
                                    if abs(src_dx) + abs(src_dy) < 1:
                                        raise ValueError("OxyMouse path too small")
                                    scale_x = target_x / src_dx
                                    scale_y = target_y / src_dy
                                    # Apply scale and small jitter
                                    for px, py in raw_points:
                                        mx = int(px * scale_x) + random.randint(-1, 2)
                                        my = int(py * scale_y) + random.randint(-1, 2)
                                        ActionChains(driver).move_by_offset(mx, my).pause(random.uniform(0.01, 0.04)).perform()
                                else:
                                    raise ValueError("Empty OxyMouse path")
                            except Exception:
                                # Fallback to existing glide if OxyMouse generation fails
                                steps = random.randint(15, 35)
                                dx_total = target_x
                                dy_total = target_y
                                step_x = int(dx_total/steps) if steps else dx_total
                                step_y = int(dy_total/steps) if steps else dy_total
                                for _ in range(steps):
                                    jitter_x = random.randint(-1,2)
                                    jitter_y = random.randint(-1,2)
                                    ActionChains(driver).move_by_offset(step_x + jitter_x, step_y + jitter_y).pause(random.uniform(0.02,0.06)).perform()
                        else:
                            # Original glide implementation when OxyMouse isn't available
                            steps = random.randint(15, 35)
                            dx_total = target_x
                            dy_total = target_y
                            step_x = int(dx_total/steps) if steps else dx_total
                            step_y = int(dy_total/steps) if steps else dy_total
                            for _ in range(steps):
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
        
        def analyze_page_content():
            """Use OCR to analyze page content and understand context"""
            try:
                # Take a screenshot for OCR analysis
                screenshot_path = f"/tmp/ocr_analysis_{int(time.time())}.png"
                driver.save_screenshot(screenshot_path)
                
                # Extract text using OCR
                import pytesseract
                from PIL import Image
                
                image = Image.open(screenshot_path)
                # Try Russian first, then English
                text_ru = pytesseract.image_to_string(image, lang='rus')
                text_en = pytesseract.image_to_string(image, lang='eng')
                
                # Combine and clean text
                full_text = (text_ru + " " + text_en).lower()
                
                # Clean up temporary file
                import os
                try:
                    os.remove(screenshot_path)
                except:
                    pass
                
                return full_text
            except Exception as e:
                print(f"OCR analysis failed: {e}")
                return ""

        def find_contextual_links(interests):
            """Find links that match user interests based on profile"""
            try:
                links = driver.find_elements(By.TAG_NAME, "a")
                clickable_links = []
                
                for link in links:
                    if not link.is_displayed():
                        continue
                    
                    href = link.get_attribute("href")
                    if not href:
                        continue
                    
                    # Skip external links and files
                    domain = target_website.replace("https://", "").replace("http://", "").split("/")[0]
                    if domain not in href or any(ext in href.lower() for ext in ['.pdf', '.doc', '.zip', '.exe', '.dmg']):
                        continue
                    
                    # Get link text and surrounding context
                    link_text = (link.text or "").lower()
                    try:
                        parent_text = (link.find_element(By.XPATH, "..").text or "").lower()
                    except:
                        parent_text = ""
                    
                    # Check if link matches interests
                    context = f"{link_text} {parent_text} {href.lower()}"
                    for interest in interests:
                        if interest.lower() in context:
                            clickable_links.append((link, interest, href))
                            break
                
                return clickable_links
            except Exception as e:
                print(f"Contextual link finding failed: {e}")
                return []

        def click_random_link():
            """Click on random links with contextual intelligence"""
            try:
                profile_interests = profile.get('interests', [])
                
                # Try to find contextually relevant links first
                if profile_interests:
                    contextual_links = find_contextual_links(profile_interests)
                    if contextual_links:
                        link, interest, href = random.choice(contextual_links)
                        print(f"Clicking contextual link ({interest}): {href}")
                        driver.execute_script("arguments[0].click();", link)
                        time.sleep(random.uniform(5, 12))  # More time for relevant content
                        return True
                
                # Fallback to random link selection
                links = driver.find_elements(By.TAG_NAME, "a")
                clickable_links = [link for link in links if link.is_displayed() and link.get_attribute("href")]
                
                if clickable_links:
                    link = random.choice(clickable_links)
                    href = link.get_attribute("href")
                    
                    # Avoid external links and certain file types
                    domain = target_website.replace("https://", "").replace("http://", "").split("/")[0]
                    if (domain in href and 
                        not any(ext in href.lower() for ext in ['.pdf', '.doc', '.zip', '.exe', '.dmg'])):
                        
                        print(f"Clicking random link: {href}")
                        driver.execute_script("arguments[0].click();", link)
                        time.sleep(random.uniform(3, 8))  # Time to "read" the new page
                        return True
            except Exception as e:
                print(f"Link clicking failed: {e}")
            return False
        
        def handle_yandex_captcha():
            """Handle Yandex CAPTCHA with 'you and not a robot' text"""
            try:
                current_url = driver.current_url.lower()
                if "yandex" not in current_url:
                    return False
                
                # Check if page contains CAPTCHA text
                page_text = driver.page_source.lower()
                captcha_indicators = [
                    "you and not a robot",
                    "вы не робот", 
                    "я не робот",
                    "i am not a robot",
                    "prove you are human"
                ]
                
                has_captcha_text = any(indicator in page_text for indicator in captcha_indicators)
                
                if has_captcha_text:
                    print("🤖 Detected Yandex CAPTCHA page - looking for checkbox...")
                    
                    # Try multiple CAPTCHA checkbox selectors
                    captcha_selectors = [
                        "//input[@type='checkbox']",
                        "//div[contains(@class, 'checkbox')]//input",
                        "//div[contains(@class, 'CheckBox')]//input", 
                        "//span[contains(@class, 'checkbox')]//input",
                        "//label[contains(@class, 'checkbox')]//input",
                        "//*[contains(@role, 'checkbox')]",
                        "//div[contains(text(), 'Я не робот')]/..//input[@type='checkbox']",
                        "//div[contains(text(), 'I am not a robot')]/..//input[@type='checkbox']",
                        "//iframe[contains(@src, 'recaptcha')]",
                        "//div[contains(@class, 'captcha')]//input[@type='checkbox']"
                    ]
                    
                    for selector in captcha_selectors:
                        try:
                            element = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.XPATH, selector))
                            )
                            
                            # Scroll element into view
                            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", element)
                            time.sleep(random.uniform(1, 2))
                            
                            # Click the checkbox
                            element.click()
                            print(f"✅ Clicked CAPTCHA checkbox using selector: {selector}")
                            
                            # Wait for CAPTCHA to process
                            time.sleep(random.uniform(3, 7))
                            
                            # Check if we're redirected away from CAPTCHA page
                            new_url = driver.current_url.lower()
                            if "captcha" not in new_url and "yandex.ru" in new_url:
                                print("🎉 Successfully passed Yandex CAPTCHA!")
                                return True
                            
                            break
                            
                        except Exception as e:
                            print(f"  ❌ CAPTCHA selector {selector} failed: {e}")
                            continue
                    
                    print("⚠️  Could not find or click CAPTCHA checkbox")
                    return False
                
            except Exception as e:
                print(f"CAPTCHA detection failed: {e}")
                return False
            
            return False

        def handle_popups():
            """Handle common popups and overlays"""
            try:
                # First check for Yandex CAPTCHA
                if handle_yandex_captcha():
                    return
                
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
        
        def interact_with_forms():
            """Interact with forms without submitting"""
            try:
                forms = driver.find_elements(By.TAG_NAME, "form")
                if not forms:
                    return False
                
                form = random.choice(forms)
                if not form.is_displayed():
                    return False
                
                # Find input fields
                inputs = form.find_elements(By.TAG_NAME, "input") + form.find_elements(By.TAG_NAME, "textarea")
                text_inputs = []
                
                for inp in inputs:
                    if not inp.is_displayed():
                        continue
                    
                    input_type = inp.get_attribute("type") or "text"
                    if input_type.lower() in ["text", "email", "tel", "search", "url"]:
                        text_inputs.append(inp)
                
                if not text_inputs:
                    return False
                
                # Fill some fields with realistic data
                sample_data = {
                    "name": ["Иван Петров", "Анна Сидорова", "Алексей Козлов"],
                    "email": ["test@example.com", "user@mail.ru", "info@domain.ru"],
                    "phone": ["+7 999 123-45-67", "8 (495) 123-45-67", "+7 (916) 555-1234"],
                    "search": ["дом", "баня", "строительство", "цена", "услуги"]
                }
                
                filled_count = 0
                for inp in text_inputs[:random.randint(1, min(3, len(text_inputs)))]:
                    try:
                        placeholder = (inp.get_attribute("placeholder") or "").lower()
                        name = (inp.get_attribute("name") or "").lower()
                        input_id = (inp.get_attribute("id") or "").lower()
                        
                        # Determine field type
                        field_context = f"{placeholder} {name} {input_id}"
                        
                        if any(word in field_context for word in ["email", "почта", "e-mail"]):
                            data = random.choice(sample_data["email"])
                        elif any(word in field_context for word in ["phone", "телефон", "тел"]):
                            data = random.choice(sample_data["phone"])
                        elif any(word in field_context for word in ["name", "имя", "фио"]):
                            data = random.choice(sample_data["name"])
                        elif any(word in field_context for word in ["search", "поиск"]):
                            data = random.choice(sample_data["search"])
                        else:
                            data = "Тестовый текст"
                        
                        # Slowly type the data
                        inp.click()
                        time.sleep(random.uniform(0.2, 0.5))
                        inp.clear()
                        
                        for char in data:
                            inp.send_keys(char)
                            time.sleep(random.uniform(0.05, 0.15))
                        
                        filled_count += 1
                        time.sleep(random.uniform(0.5, 1.5))
                        
                    except Exception as e:
                        print(f"Failed to fill input: {e}")
                        continue
                
                if filled_count > 0:
                    print(f"Filled {filled_count} form fields (without submitting)")
                    time.sleep(random.uniform(2, 5))  # Look at filled form
                    return True
                
            except Exception as e:
                print(f"Form interaction failed: {e}")
            
            return False

        def simulate_reading():
            """Simulate reading behavior with pauses based on profile"""
            base_time = random.uniform(5, 15)
            profile_adjusted_time = base_time * profile.get('read_speed_multiplier', 1.0)
            reading_time = max(1, profile_adjusted_time)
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
                
                # Choose actions based on behavioral profile with some randomness
                profile_weights = profile.get('action_weights', {})
                actions = [
                    ("scroll", human_scroll, profile_weights.get('scroll', 0.30) * random.uniform(0.8, 1.2)),
                    ("mouse_move", human_mouse_movement, profile_weights.get('mouse_move', 0.25) * random.uniform(0.8, 1.2)),
                    ("click_link", click_random_link, profile_weights.get('click_link', 0.20) * random.uniform(0.8, 1.2)),
                    ("select_text", select_some_text, profile_weights.get('select_text', 0.10) * random.uniform(0.8, 1.2)),
                    ("form_interact", interact_with_forms, profile_weights.get('form_interact', 0.10) * random.uniform(0.8, 1.2)),
                    ("read", simulate_reading, profile_weights.get('read', 0.05) * random.uniform(0.8, 1.2))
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
                    elif action_name == "select_text":
                        # Count text selections as interactions
                        pass
                    elif action_name == "form_interact":
                        # Count form interactions as clicks
                        if action_func():  # Only count if successful
                            click_count += 1
                        continue  # Skip the regular action_func call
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
                "profile_name": profile.get('profile_name', 'default'),
                "was_returning_visitor": returning_behavior['is_returning']
            }
            print("METRICS " + _json.dumps(metrics, ensure_ascii=False))
            
            # Update session memory
            visit_data = {
                'duration': elapsed_time,
                'final_url': driver.current_url,
                'user_agent': chosen_user_agent,
                'viewport_size': f"{width}x{height}",
                'profile_used': profile.get('profile_name', 'default'),
                'clicks': click_count,
                'scrolls': scroll_count,
                'actions': action_count
            }
            
            import subprocess
            visit_json = _json.dumps(visit_data)
            subprocess.Popen([
                "/usr/bin/python3", "-c",
                f"import sys; sys.path.append('/var/www'); from session_memory import update_session_memory; import json; update_session_memory('{target_website}', json.loads('''{visit_json}'''))"
            ])
            
        except Exception as e:
            print(f"Failed to update metrics or session memory: {e}")
        
    except Exception as e:
        print(f"CRITICAL ERROR in human_like_browser: {e}")
    finally:
        if driver:
            print("Closing browser...")
            driver.quit()
        
        # Browser cleanup completed

def main():
    """Main function to handle command line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Human-like browser automation')
    parser.add_argument('url', help='Target website URL')
    parser.add_argument('--duration', type=int, default=300, help='Session duration in seconds')
    parser.add_argument('--proxy', help='Proxy URL (overrides environment)')
    parser.add_argument('--window-size', help='Browser window size (e.g., 1366x768)')
    parser.add_argument('--profile', help='Behavioral profile name')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    
    args = parser.parse_args()
    
    target_website = args.url
    
    # Add protocol if missing
    if not target_website.startswith(('http://', 'https://')):
        target_website = 'https://' + target_website
    
    duration = args.duration

    # Optional proxy URL from CLI arg or environment variable
    proxy_url = args.proxy
    if not proxy_url:
        try:
            import os
            proxy_url = os.environ.get('PROXY')
        except Exception:
            proxy_url = None

    # Optional window size
    window_size_arg = args.window_size

    # Optional profile name
    profile_name = args.profile
    
    print(f"Target Website: {target_website}")
    print(f"Session Duration: {duration} seconds")
    print("-" * 50)
    
    human_like_browser(target_website, duration, proxy_url, window_size_arg, profile_name)

if __name__ == "__main__":
    main()
