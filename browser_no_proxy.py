#!/usr/bin/env python3
"""
Browser wrapper that runs without proxy to avoid ChromeDriver issues
We'll handle IP diversity at the server level instead
"""

import os
import sys
import subprocess
import random

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python3 browser_no_proxy.py <url> [other human_browser.py args]")
        sys.exit(1)
    
    url = sys.argv[1]
    args = sys.argv[1:]  # Pass all arguments to human_browser.py
    
    print(f"🚀 Starting browser without proxy: {' '.join(args)}")
    
    try:
        # Run human_browser.py directly without proxy
        browser_cmd = ["python3", "/var/www/human_browser.py"] + args
        result = subprocess.run(browser_cmd)
        sys.exit(result.returncode)
    except KeyboardInterrupt:
        print("\n🛑 Browser session interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Browser failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

