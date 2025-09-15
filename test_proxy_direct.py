#!/usr/bin/env python3

import requests
import sys

def test_proxy_direct(proxy_url, target_url):
    """Test proxy connection directly"""
    try:
        proxies = {
            'http': proxy_url,
            'https': proxy_url
        }
        
        print(f"Testing proxy: {proxy_url[:50]}...")
        print(f"Target: {target_url}")
        
        response = requests.get(target_url, proxies=proxies, timeout=15)
        
        print(f"Status: {response.status_code}")
        print(f"Content length: {len(response.content)}")
        
        # Check if we got the actual website content
        content_lower = response.text.lower()
        if 'бревно' in content_lower or 'брус' in content_lower or 'строительство' in content_lower:
            print("✅ SUCCESS: Got actual website content")
            return True
        elif 'error' in content_lower or 'not found' in content_lower:
            print("❌ FAILED: Got error page")
            print(f"Content preview: {response.text[:200]}")
            return False
        else:
            print("⚠️  UNKNOWN: Got unexpected content")
            print(f"Content preview: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ FAILED: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 test_proxy_direct.py <proxy_url> <target_url>")
        sys.exit(1)
    
    proxy_url = sys.argv[1]
    target_url = sys.argv[2]
    
    success = test_proxy_direct(proxy_url, target_url)
    sys.exit(0 if success else 1)

