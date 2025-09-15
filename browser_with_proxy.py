#!/usr/bin/env python3
"""
Browser wrapper that sets up proxy environment and runs human_browser.py
This eliminates browser-level proxy configuration issues
"""

import os
import sys
import subprocess
import random
import json

def load_proxy_list():
    """Load proxy list from file"""
    try:
        with open('/var/www/proxies.txt', 'r') as f:
            proxies = [line.strip() for line in f if line.strip()]
        return proxies
    except FileNotFoundError:
        print("No proxies.txt file found")
        return []

def get_random_proxy():
    """Get a random proxy from the list"""
    proxies = load_proxy_list()
    if not proxies:
        return None
    return random.choice(proxies)

def set_proxy_environment(proxy_url):
    """Set proxy environment variables"""
    if not proxy_url:
        return False
    
    # Set all common proxy environment variables
    os.environ['HTTP_PROXY'] = proxy_url
    os.environ['HTTPS_PROXY'] = proxy_url
    os.environ['http_proxy'] = proxy_url
    os.environ['https_proxy'] = proxy_url
    os.environ['ALL_PROXY'] = proxy_url
    os.environ['all_proxy'] = proxy_url
    
    print(f"🌐 Proxy environment set: {proxy_url}")
    return True

def test_proxy_connection():
    """Test if proxy is working"""
    try:
        import requests
        response = requests.get("https://httpbin.org/ip", timeout=10)
        ip_info = response.json()
        print(f"📍 Current IP: {ip_info.get('origin', 'Unknown')}")
        return True
    except Exception as e:
        print(f"❌ Proxy test failed: {e}")
        return False

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python3 browser_with_proxy.py <url> [--no-proxy] [other human_browser.py args]")
        sys.exit(1)
    
    url = sys.argv[1]
    use_proxy = "--no-proxy" not in sys.argv
    
    # Remove --no-proxy from args if present
    args = [arg for arg in sys.argv[1:] if arg != "--no-proxy"]
    
    if use_proxy:
        # Get random proxy
        proxy_url = get_random_proxy()
        if proxy_url:
            # Set proxy environment
            set_proxy_environment(proxy_url)
            
            # Test proxy connection
            if test_proxy_connection():
                print("✅ Proxy connection verified")
            else:
                print("⚠️  Proxy test failed, but continuing...")
        else:
            print("⚠️  No proxy available, running without proxy")
    else:
        print("🚫 Running without proxy (--no-proxy specified)")
    
    # Run human_browser.py with the proxy environment
    browser_cmd = ["python3", "/var/www/human_browser.py"] + args
    
    print(f"🚀 Starting browser: {' '.join(browser_cmd)}")
    
    try:
        # Run with inherited environment (including proxy vars)
        result = subprocess.run(browser_cmd, env=os.environ)
        sys.exit(result.returncode)
    except KeyboardInterrupt:
        print("\n🛑 Browser session interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Browser failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

