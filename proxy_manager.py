#!/usr/bin/env python3

import json
import os
import time
import requests
import random
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = "/var/www"
PROXIES_FILE = os.path.join(BASE_DIR, "proxies.txt")
PROXY_HEALTH_FILE = os.path.join(BASE_DIR, "proxy_health.json")
DISABLED_PROXIES_FILE = os.path.join(BASE_DIR, "disabled_proxies.txt")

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

def load_proxies():
    """Load active proxies from file"""
    try:
        with open(PROXIES_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
    except Exception:
        return []

def load_disabled_proxies():
    """Load disabled proxies from file"""
    try:
        with open(DISABLED_PROXIES_FILE, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except Exception:
        return []

def save_proxies(proxies):
    """Save active proxies to file"""
    with open(PROXIES_FILE, "w", encoding="utf-8") as f:
        for proxy in proxies:
            f.write(proxy + "\n")

def save_disabled_proxies(proxies):
    """Save disabled proxies to file"""
    with open(DISABLED_PROXIES_FILE, "w", encoding="utf-8") as f:
        for proxy in proxies:
            f.write(proxy + "\n")

def test_proxy(proxy_url, test_urls=None, timeout=10):
    """Test a single proxy and return performance metrics"""
    if test_urls is None:
        test_urls = [
            "http://httpbin.org/ip",
            "https://ipapi.co/json/",
            "http://icanhazip.com"
        ]
    
    proxy_dict = None
    if proxy_url.startswith("http://"):
        proxy_dict = {"http": proxy_url, "https": proxy_url}
    elif proxy_url.startswith("socks5://"):
        proxy_dict = {"http": proxy_url, "https": proxy_url}
    else:
        # Assume http if no protocol specified
        proxy_dict = {"http": f"http://{proxy_url}", "https": f"http://{proxy_url}"}
    
    results = []
    for test_url in test_urls:
        try:
            start_time = time.time()
            response = requests.get(test_url, proxies=proxy_dict, timeout=timeout)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                results.append({
                    'url': test_url,
                    'success': True,
                    'response_time': response_time,
                    'status_code': response.status_code
                })
            else:
                results.append({
                    'url': test_url,
                    'success': False,
                    'response_time': response_time,
                    'status_code': response.status_code,
                    'error': f"HTTP {response.status_code}"
                })
        except requests.exceptions.Timeout:
            results.append({
                'url': test_url,
                'success': False,
                'response_time': timeout,
                'error': 'timeout'
            })
        except requests.exceptions.ConnectionError as e:
            results.append({
                'url': test_url,
                'success': False,
                'response_time': 0,
                'error': f'connection_error: {str(e)[:100]}'
            })
        except Exception as e:
            results.append({
                'url': test_url,
                'success': False,
                'response_time': 0,
                'error': f'unknown_error: {str(e)[:100]}'
            })
    
    # Calculate overall metrics
    successful_tests = [r for r in results if r['success']]
    success_rate = len(successful_tests) / len(results) if results else 0
    avg_response_time = sum(r['response_time'] for r in successful_tests) / len(successful_tests) if successful_tests else 999
    
    return {
        'proxy': proxy_url,
        'success_rate': success_rate,
        'avg_response_time': avg_response_time,
        'tests_run': len(results),
        'successful_tests': len(successful_tests),
        'test_results': results,
        'tested_at': datetime.now().isoformat(),
        'is_working': success_rate >= 0.5 and avg_response_time < 15
    }

def test_all_proxies(max_workers=10):
    """Test all proxies in parallel"""
    proxies = load_proxies()
    if not proxies:
        print("No proxies to test")
        return {}
    
    print(f"Testing {len(proxies)} proxies with {max_workers} workers...")
    
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all proxy tests
        future_to_proxy = {executor.submit(test_proxy, proxy): proxy for proxy in proxies}
        
        # Collect results as they complete
        for future in as_completed(future_to_proxy):
            proxy = future_to_proxy[future]
            try:
                result = future.result()
                results[proxy] = result
                status = "✓" if result['is_working'] else "✗"
                print(f"{status} {proxy}: {result['success_rate']:.1%} success, {result['avg_response_time']:.1f}s avg")
            except Exception as e:
                print(f"✗ {proxy}: Test failed - {e}")
                results[proxy] = {
                    'proxy': proxy,
                    'success_rate': 0,
                    'avg_response_time': 999,
                    'is_working': False,
                    'error': str(e),
                    'tested_at': datetime.now().isoformat()
                }
    
    return results

def update_proxy_health(visit_result):
    """Update proxy health based on visit result"""
    proxy = visit_result.get('proxy', '(none)')
    if proxy == '(none)' or not proxy:
        return
    
    health_data = load_json(PROXY_HEALTH_FILE, {})
    
    if proxy not in health_data:
        health_data[proxy] = {
            'success_count': 0,
            'fail_count': 0,
            'total_response_time': 0,
            'last_success': None,
            'last_failure': None,
            'domains_used': [],
            'created_at': datetime.now().isoformat()
        }
    
    proxy_stats = health_data[proxy]
    
    if visit_result['success']:
        proxy_stats['success_count'] += 1
        proxy_stats['total_response_time'] += visit_result.get('duration', 0)
        proxy_stats['last_success'] = datetime.now().isoformat()
    else:
        proxy_stats['fail_count'] += 1
        proxy_stats['last_failure'] = datetime.now().isoformat()
    
    # Update derived metrics
    total_attempts = proxy_stats['success_count'] + proxy_stats['fail_count']
    proxy_stats['success_rate'] = proxy_stats['success_count'] / total_attempts if total_attempts > 0 else 0
    proxy_stats['avg_response_time'] = proxy_stats['total_response_time'] / proxy_stats['success_count'] if proxy_stats['success_count'] > 0 else 0
    proxy_stats['is_healthy'] = proxy_stats['success_rate'] >= 0.7 and total_attempts >= 3
    
    save_json(PROXY_HEALTH_FILE, health_data)

def disable_unhealthy_proxies(min_attempts=5, max_failure_rate=0.3):
    """Disable proxies with high failure rates"""
    health_data = load_json(PROXY_HEALTH_FILE, {})
    active_proxies = load_proxies()
    disabled_proxies = load_disabled_proxies()
    
    newly_disabled = []
    
    for proxy, stats in health_data.items():
        total_attempts = stats.get('success_count', 0) + stats.get('fail_count', 0)
        success_rate = stats.get('success_rate', 0)
        
        # Disable if enough attempts and low success rate
        if (total_attempts >= min_attempts and 
            success_rate < (1 - max_failure_rate) and 
            proxy in active_proxies):
            
            active_proxies.remove(proxy)
            disabled_proxies.append(proxy)
            newly_disabled.append(proxy)
            print(f"Disabled proxy {proxy}: {success_rate:.1%} success rate over {total_attempts} attempts")
    
    if newly_disabled:
        save_proxies(active_proxies)
        save_disabled_proxies(disabled_proxies)
        print(f"Disabled {len(newly_disabled)} unhealthy proxies")
    
    return newly_disabled

def reenable_proxies(test_before_enable=True):
    """Re-test and potentially re-enable disabled proxies"""
    disabled_proxies = load_disabled_proxies()
    if not disabled_proxies:
        print("No disabled proxies to re-enable")
        return []
    
    print(f"Re-testing {len(disabled_proxies)} disabled proxies...")
    
    re_enabled = []
    still_disabled = []
    
    for proxy in disabled_proxies:
        if test_before_enable:
            result = test_proxy(proxy)
            if result['is_working']:
                # Re-enable this proxy
                active_proxies = load_proxies()
                active_proxies.append(proxy)
                save_proxies(active_proxies)
                re_enabled.append(proxy)
                print(f"✓ Re-enabled proxy {proxy}")
            else:
                still_disabled.append(proxy)
                print(f"✗ Proxy {proxy} still not working")
        else:
            # Re-enable without testing (give it another chance)
            active_proxies = load_proxies()
            active_proxies.append(proxy)
            save_proxies(active_proxies)
            re_enabled.append(proxy)
    
    # Update disabled proxies file
    save_disabled_proxies(still_disabled)
    
    if re_enabled:
        print(f"Re-enabled {len(re_enabled)} proxies")
    
    return re_enabled

def get_smart_proxy(domain=None, exclude_recent=True):
    """Get a smart proxy selection based on health and usage patterns"""
    health_data = load_json(PROXY_HEALTH_FILE, {})
    active_proxies = load_proxies()
    
    if not active_proxies:
        return None
    
    # Filter to healthy proxies if we have health data
    healthy_proxies = []
    for proxy in active_proxies:
        if proxy in health_data:
            stats = health_data[proxy]
            if stats.get('is_healthy', False):
                healthy_proxies.append((proxy, stats))
        else:
            # Unknown proxy, give it a chance
            healthy_proxies.append((proxy, {'success_rate': 0.5, 'avg_response_time': 5}))
    
    if not healthy_proxies:
        # No healthy proxies, pick randomly from active
        return random.choice(active_proxies)
    
    # Weight by success rate and response time
    weights = []
    for proxy, stats in healthy_proxies:
        success_rate = stats.get('success_rate', 0.5)
        response_time = stats.get('avg_response_time', 5)
        
        # Higher success rate and lower response time = higher weight
        weight = success_rate * (10 / max(response_time, 1))
        weights.append(weight)
    
    # Weighted random selection
    total_weight = sum(weights)
    if total_weight == 0:
        return random.choice(active_proxies)
    
    rand_val = random.random() * total_weight
    cumulative = 0
    
    for i, (proxy, stats) in enumerate(healthy_proxies):
        cumulative += weights[i]
        if rand_val <= cumulative:
            return proxy
    
    # Fallback
    return healthy_proxies[0][0]

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Proxy Management Tool")
    parser.add_argument("--test", action="store_true", help="Test all active proxies")
    parser.add_argument("--disable-unhealthy", action="store_true", help="Disable unhealthy proxies")
    parser.add_argument("--reenable", action="store_true", help="Re-test and re-enable disabled proxies")
    parser.add_argument("--stats", action="store_true", help="Show proxy statistics")
    parser.add_argument("--smart-pick", action="store_true", help="Pick a smart proxy")
    
    args = parser.parse_args()
    
    if args.test:
        results = test_all_proxies()
        working = sum(1 for r in results.values() if r['is_working'])
        print(f"\nTest complete: {working}/{len(results)} proxies working")
    
    elif args.disable_unhealthy:
        disabled = disable_unhealthy_proxies()
        print(f"Disabled {len(disabled)} unhealthy proxies")
    
    elif args.reenable:
        re_enabled = reenable_proxies()
        print(f"Re-enabled {len(re_enabled)} proxies")
    
    elif args.stats:
        health_data = load_json(PROXY_HEALTH_FILE, {})
        active_proxies = load_proxies()
        disabled_proxies = load_disabled_proxies()
        
        print(f"Active proxies: {len(active_proxies)}")
        print(f"Disabled proxies: {len(disabled_proxies)}")
        print(f"Tracked proxies: {len(health_data)}")
        
        if health_data:
            healthy = sum(1 for stats in health_data.values() if stats.get('is_healthy', False))
            print(f"Healthy proxies: {healthy}/{len(health_data)}")
    
    elif args.smart_pick:
        proxy = get_smart_proxy()
        print(f"Smart pick: {proxy}")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()


