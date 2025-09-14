
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import time
import random
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def run_yandex_robot(search_term, target_website):
    # Set up Chrome options for headless browsing
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Run in headless mode
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.75 Safari/537.36")
    
    # Specify the path to chromedriver. On a VPS, you might need to install it separately.
    # For example: sudo apt-get install chromium-chromedriver
    chromedriver_path = "/usr/bin/chromedriver" # Adjust this path if necessary
    print(f"DEBUG: Using chromedriver from: {chromedriver_path}")
    service = Service(executable_path=chromedriver_path)

    driver = None
    try:
        driver = webdriver.Chrome(service=service, options=chrome_options)

        def log_page_state(stage_name):
            timestamp = int(time.time())
            screenshot_path = f"/var/www/error_screenshot_{stage_name}_{timestamp}.png"
            html_path = f"/var/www/error_page_source_{stage_name}_{timestamp}.html"
            try:
                driver.save_screenshot(screenshot_path)
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                print(f"DEBUG: Saved screenshot to {screenshot_path}")
                print(f"DEBUG: Saved page source to {html_path}")
                print(f"DEBUG: Current URL at failure: {driver.current_url}")
            except Exception as e:
                print(f"DEBUG: Could not save page state: {e}")

        # --- New function to handle overlays and pop-ups ---
        def handle_overlays():
            print("DEBUG: Checking for and handling overlays...")
            
            # Handle multiple types of close buttons with more generic locators
            close_selectors = [
                "//button[contains(text(), '×')]",
                "//span[contains(text(), '×')]", 
                "//button[contains(text(), '✕')]",
                "//span[contains(text(), '✕')]",
                "//button[contains(@class, 'close')]",
                "//button[contains(@class, 'Close')]",
                "//div[contains(@class, 'close')]//button",
                "//div[contains(@class, 'Close')]//button",
                "//*[contains(@aria-label, 'close')]",
                "//*[contains(@aria-label, 'Close')]"
            ]
            
            for selector in close_selectors:
                try:
                    close_button = WebDriverWait(driver, 2).until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    close_button.click()
                    print(f"DEBUG: Closed overlay using selector: {selector}")
                    time.sleep(random.uniform(1, 2))
                    break
                except:
                    continue

            # Handle the 'Понятно' (Understood) button for recommendation technologies
            try:
                understood_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Понятно')] | //button[contains(., 'Understood')] | //button[contains(., 'понятно')]"))
                )
                understood_button.click()
                print("DEBUG: Clicked 'Понятно' (Understood) button.")
                time.sleep(random.uniform(1, 2))
            except Exception as e:
                print(f"DEBUG: No 'Понятно' button found or could not click: {e}")
            
        def handle_captcha_page():
            # Check if the current page is a Yandex CAPTCHA page or Dzen.ru redirect
            if "yandex.ru/captcha" in driver.current_url or "dzen.ru" in driver.current_url:
                print(f"Detected CAPTCHA or Dzen.ru redirection at {driver.current_url}. Attempting to solve...")
                
                # Try multiple CAPTCHA locators
                captcha_selectors = [
                    "//input[@type='checkbox']",
                    "//div[contains(text(), 'Я не робот')]",
                    "//div[contains(text(), 'I am not a robot')]",
                    "//button[contains(text(), 'Я не робот')]",
                    "//button[contains(text(), 'I am not a robot')]",
                    "//span[contains(text(), 'Я не робот')]",
                    "//span[contains(text(), 'I am not a robot')]",
                    "//*[contains(@class, 'checkbox')]",
                    "//*[contains(@class, 'Checkbox')]",
                    "//*[contains(@id, 'checkbox')]"
                ]
                
                for selector in captcha_selectors:
                    try:
                        captcha_element = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        captcha_element.click()
                        print(f"DEBUG: Clicked CAPTCHA using selector: {selector}")
                        time.sleep(random.uniform(5, 10))
                        
                        # Check if we're redirected away from CAPTCHA or Dzen
                        if "yandex.ru/search" in driver.current_url or "yandex.ru" in driver.current_url:
                            print("DEBUG: Successfully passed CAPTCHA and is on Yandex search/main page")
                            return True
                        elif "dzen.ru" in driver.current_url:
                            print("DEBUG: Still on Dzen.ru after CAPTCHA attempt. Trying to navigate back to Yandex.")
                            driver.get("https://www.yandex.ru")
                            time.sleep(random.uniform(3, 5))
                            if "yandex.ru" in driver.current_url:
                                print("DEBUG: Successfully navigated to Yandex after Dzen.ru redirection.")
                                return True
                            else:
                                print(f"ERROR: Failed to navigate back to Yandex from Dzen.ru. Current URL: {driver.current_url}")
                                return False
                        else:
                            # If not Yandex or Dzen, try to navigate to Yandex anyway
                            driver.get("https://www.yandex.ru")
                            time.sleep(random.uniform(3, 5))
                            if "yandex.ru" in driver.current_url:
                                print("DEBUG: Successfully navigated to Yandex after unknown redirection.")
                                return True
                            else:
                                print(f"ERROR: Failed to navigate back to Yandex after unknown redirection. Current URL: {driver.current_url}")
                                return False
                        break # Exit loop if CAPTCHA handled
                    except Exception as e:
                        print(f"DEBUG: CAPTCHA selector {selector} failed: {e}")
                        continue
                
                print(f"ERROR: Could not solve CAPTCHA or navigate away from Dzen.ru at {driver.current_url}")
                log_page_state("captcha_solving_failure")
                return False
            return True

        driver.get("https://www.yandex.ru")
        handle_overlays() # Call the new function to dismiss overlays
        
        # Final check - ensure we're on a Yandex page
        if "yandex.ru" not in driver.current_url:
            print(f"ERROR: Not on Yandex page after all attempts. Current URL: {driver.current_url}. Aborting session.")
            log_page_state("final_navigation_failure")
            return

        # --- New priority: Try to find search box and type immediately ---
        print("DEBUG: Attempting to find search box and type directly.")
        search_box_found_and_typed = False
        try:
            search_box = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.NAME, "text"))
            )
            search_box.send_keys(search_term)
            search_box.send_keys(Keys.RETURN)
            print("DEBUG: Successfully entered search term and submitted directly.")
            search_box_found_and_typed = True
        except Exception as e:
            print(f"DEBUG: Initial search box attempt failed: {e}. Will try handling overlays/captcha.")
            log_page_state("initial_search_box_failure")

        if not search_box_found_and_typed:
            # If direct search input failed, then try handling overlays and CAPTCHA
            handle_overlays() # Call the new function to dismiss overlays
            
            # Attempt to handle CAPTCHA or Dzen.ru redirection immediately after initial navigation
            if not handle_captcha_page():
                print("ERROR: Failed to handle CAPTCHA. Aborting session.")
                log_page_state("captcha_final_failure")
                return

            # Final check - ensure we're on a Yandex page after handling
            if "yandex.ru" not in driver.current_url:
                print(f"ERROR: Not on Yandex page after all attempts to handle overlays/captcha. Current URL: {driver.current_url}. Aborting session.")
                log_page_state("final_navigation_failure_after_handling")
                return

            # Now, proceed with finding the search box if we're on a Yandex page
            print("DEBUG: Retrying to find search box on Yandex after handling overlays/captcha.")
            try:
                search_box = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.NAME, "text"))
                )
                search_box.send_keys(search_term)
                search_box.send_keys(Keys.RETURN)
                print("DEBUG: Successfully entered search term and submitted after handling overlays/captcha.")
                search_box_found_and_typed = True
            except Exception as e:
                print(f"ERROR: Could not find search box or enter search term after handling: {e}")
                log_page_state("search_box_failure_after_handling")
                return

        if not search_box_found_and_typed:
            print("CRITICAL ERROR: Search term could not be entered after all attempts. Aborting.")
            return

        # Loop through search results pages
        for page_num in range(1, 21): # Check up to 20 pages
            print(f"Searching on page {page_num} for {target_website}")
            time.sleep(random.uniform(2, 5)) # Simulate human-like delay
            
            search_result_links = driver.find_elements(By.CSS_SELECTOR, "li.serp-item a.link_theme_normal")
            
            print(f"Found {len(search_result_links)} search results on page {page_num}.")
            for i, link in enumerate(search_result_links):
                href = link.get_attribute("href")
                text = link.text
                print(f"  Result {i+1}: Text: {text}, URL: {href}")

            found_link = False
            for link in search_result_links:
                href = link.get_attribute("href")
                if href and target_website in href:
                    print(f"Found target website: {href} on page {page_num}")
                    link.click()
                    found_link = True
                    break
            
            if found_link:
                break
            
            try:
                next_page_link = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, f"//div[contains(@class, 'pager')]//a[contains(., '{page_num + 1}')] | //a[contains(@aria-label, 'Следующая страница')] | //a[contains(text(), 'Дальше')] | //a[contains(text(), 'next')] "))
                )
                next_page_link.click()
                print(f"Navigated to page {page_num + 1}")
            except Exception as e:
                print(f"ERROR: Could not find next page button or reached last page at {driver.current_url}: {e}")
                log_page_state(f"next_page_failure_p{page_num}")
                break
                
        if found_link:
            print(f"Spending 3-5 minutes on {target_website}")
            time.sleep(random.uniform(180, 300)) # 3-5 minutes
        else:
            print(f"Target website {target_website} not found within 20 pages.")
            
    except Exception as e:
        print(f"CRITICAL ERROR in run_yandex_robot: {e}")
        if driver:
            log_page_state("critical_error")
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    search_term = "стройка com"
    target_website = "стройка.com"
    
    run_yandex_robot(search_term, target_website)
    print("Robot script is ready. Please uncomment and modify the example usage to run.")
