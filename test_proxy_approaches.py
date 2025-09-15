#!/usr/bin/env python3
"""
Test different proxy approaches to see which works best
"""

import subprocess
import time
import requests
import os

def test_direct_proxy():
    """Test direct proxy connection"""
    print("=== Testing Direct Proxy Connection ===")
    proxy_url = "socks5://oc-30c589bac4aada469fceae8cacdfb35bb79695cfdd8f699efcaeb188745ddffb-country-RU-session-91ee1:a57qvx0meuli@proxy.oculus-proxy.com:31115"
    
    try:
        response = requests.get("https://httpbin.org/ip", 
                              proxies={"http": proxy_url, "https": proxy_url}, 
                              timeout=10)
        print(f"✅ Direct proxy works: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Direct proxy failed: {e}")
        return False

def test_proxy_tunnel():
    """Test proxy tunnel approach"""
    print("\n=== Testing Proxy Tunnel ===")
    
    # Start proxy tunnel in background
    tunnel_cmd = [
        "python3", "/var/www/proxy_tunnel.py", "8888",
        "proxy.oculus-proxy.com", "31115",
        "oc-30c589bac4aada469fceae8cacdfb35bb79695cfdd8f699efcaeb188745ddffb-country-RU-session-91ee1",
        "a57qvx0meuli"
    ]
    
    try:
        # Start tunnel
        tunnel_process = subprocess.Popen(tunnel_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(3)  # Give tunnel time to start
        
        # Test tunnel
        response = requests.get("https://httpbin.org/ip", 
                              proxies={"http": "http://127.0.0.1:8888", "https": "http://127.0.0.1:8888"}, 
                              timeout=10)
        print(f"✅ Proxy tunnel works: {response.json()}")
        
        # Clean up
        tunnel_process.terminate()
        return True
        
    except Exception as e:
        print(f"❌ Proxy tunnel failed: {e}")
        try:
            tunnel_process.terminate()
        except:
            pass
        return False

def test_environment_proxy():
    """Test environment variable proxy"""
    print("\n=== Testing Environment Proxy ===")
    
    proxy_url = "socks5://oc-30c589bac4aada469fceae8cacdfb35bb79695cfdd8f699efcaeb188745ddffb-country-RU-session-91ee1:a57qvx0meuli@proxy.oculus-proxy.com:31115"
    
    # Set environment variables
    env = os.environ.copy()
    env['HTTP_PROXY'] = proxy_url
    env['HTTPS_PROXY'] = proxy_url
    env['http_proxy'] = proxy_url
    env['https_proxy'] = proxy_url
    
    try:
        # Test with curl
        result = subprocess.run(['curl', '-s', 'https://httpbin.org/ip'], 
                              env=env, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ Environment proxy works: {result.stdout}")
            return True
        else:
            print(f"❌ Environment proxy failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Environment proxy failed: {e}")
        return False

def main():
    print("Testing different proxy approaches...\n")
    
    results = {
        "Direct Proxy": test_direct_proxy(),
        "Proxy Tunnel": test_proxy_tunnel(),
        "Environment Proxy": test_environment_proxy()
    }
    
    print("\n=== Results Summary ===")
    for approach, success in results.items():
        status = "✅ WORKS" if success else "❌ FAILED"
        print(f"{approach}: {status}")
    
    # Recommend best approach
    working_approaches = [k for k, v in results.items() if v]
    if working_approaches:
        print(f"\n🎯 Recommended approach: {working_approaches[0]}")
    else:
        print("\n⚠️  No proxy approaches worked. Consider using direct IP or different proxy provider.")

if __name__ == "__main__":
    main()

