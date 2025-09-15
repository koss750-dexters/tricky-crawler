#!/usr/bin/env python3
"""
Browser wrapper that uses a proxy tunnel for web traffic only
This avoids ChromeDriver communication issues
"""

import os
import sys
import subprocess
import random
import time
import threading
import socket
import requests

def start_proxy_tunnel(proxy_url, local_port=8888):
    """Start a simple HTTP proxy tunnel"""
    try:
        # Parse proxy URL
        if proxy_url.startswith('socks5://'):
            # For SOCKS5, we'll use a simple tunnel
            proxy_parts = proxy_url.replace('socks5://', '').split('@')
            if len(proxy_parts) == 2:
                auth, host_port = proxy_parts
                user, password = auth.split(':')
                host, port = host_port.split(':')
            else:
                host, port = proxy_parts[0].split(':')
                user, password = None, None
        else:
            print(f"Unsupported proxy type: {proxy_url}")
            return None
        
        # Start tunnel process
        tunnel_cmd = [
            "python3", "/var/www/proxy_tunnel.py", str(local_port),
            host, port, user or "", password or ""
        ]
        
        tunnel_process = subprocess.Popen(tunnel_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(2)  # Give tunnel time to start
        
        # Test tunnel
        try:
            response = requests.get("https://httpbin.org/ip", 
                                  proxies={"http": f"http://127.0.0.1:{local_port}", 
                                          "https": f"http://127.0.0.1:{local_port}"}, 
                                  timeout=5)
            print(f"✅ Proxy tunnel working: {response.json()}")
            return tunnel_process
        except Exception as e:
            print(f"❌ Tunnel test failed: {e}")
            tunnel_process.terminate()
            return None
            
    except Exception as e:
        print(f"❌ Failed to start tunnel: {e}")
        return None

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python3 browser_with_tunnel.py <url> [--no-proxy] [other human_browser.py args]")
        sys.exit(1)
    
    url = sys.argv[1]
    use_proxy = "--no-proxy" not in sys.argv
    
    # Remove --no-proxy from args if present
    args = [arg for arg in sys.argv[1:] if arg != "--no-proxy"]
    
    tunnel_process = None
    
    if use_proxy:
        # Load proxy list
        try:
            with open('/var/www/proxies.txt', 'r') as f:
                proxies = [line.strip() for line in f if line.strip()]
            
            if proxies:
                proxy_url = random.choice(proxies)
                print(f"🌐 Using proxy: {proxy_url}")
                
                # Start proxy tunnel
                tunnel_process = start_proxy_tunnel(proxy_url)
                if tunnel_process:
                    # Set environment to use tunnel
                    os.environ['HTTP_PROXY'] = 'http://127.0.0.1:8888'
                    os.environ['HTTPS_PROXY'] = 'http://127.0.0.1:8888'
                    print("✅ Proxy tunnel environment set")
                else:
                    print("⚠️  Tunnel failed, running without proxy")
            else:
                print("⚠️  No proxies available, running without proxy")
        except FileNotFoundError:
            print("⚠️  No proxies.txt file found, running without proxy")
    else:
        print("🚫 Running without proxy (--no-proxy specified)")
    
    # Run human_browser.py
    browser_cmd = ["python3", "/var/www/human_browser.py"] + args
    
    print(f"🚀 Starting browser: {' '.join(browser_cmd)}")
    
    try:
        # Run with inherited environment
        result = subprocess.run(browser_cmd, env=os.environ)
        return result.returncode
    except KeyboardInterrupt:
        print("\n🛑 Browser session interrupted")
        return 1
    except Exception as e:
        print(f"❌ Browser failed: {e}")
        return 1
    finally:
        # Clean up tunnel
        if tunnel_process:
            print("🧹 Cleaning up proxy tunnel...")
            tunnel_process.terminate()
            try:
                tunnel_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                tunnel_process.kill()

if __name__ == "__main__":
    sys.exit(main())

