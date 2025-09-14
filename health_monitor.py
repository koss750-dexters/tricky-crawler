#!/usr/bin/env python3

import json
import os
import time
from datetime import datetime, timedelta
from collections import defaultdict
import glob

BASE_DIR = "/var/www"
LOG_DIR = os.path.join(BASE_DIR, "site_logs")
HEALTH_FILE = os.path.join(BASE_DIR, "health_data.json")
PROXY_HEALTH_FILE = os.path.join(BASE_DIR, "proxy_health.json")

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

def parse_log_line(line):
    """Parse a log line to extract metrics"""
    try:
        # Format: "15-09-2025 01:12:27 session with proxy=... took 50.5s, clicks=2, scrolls=3, final=... screenshot=..."
        parts = line.split(" session with ")
        if len(parts) < 2:
            return None
        
        timestamp_str = parts[0]
        details = parts[1]
        
        # Parse timestamp
        try:
            timestamp = datetime.strptime(timestamp_str, "%d-%m-%Y %H:%M:%S")
        except:
            return None
        
        # Extract metrics
        metrics = {}
        metrics['timestamp'] = timestamp.isoformat()
        
        # Parse proxy
        if "proxy=" in details:
            proxy_part = details.split("proxy=")[1].split(" ")[0]
            metrics['proxy'] = proxy_part
            metrics['used_proxy'] = proxy_part != "(none)"
        
        # Parse duration
        if "took " in details:
            duration_part = details.split("took ")[1].split("s,")[0]
            try:
                metrics['duration'] = float(duration_part)
            except:
                metrics['duration'] = 0
        
        # Parse clicks and scrolls
        if "clicks=" in details:
            clicks_part = details.split("clicks=")[1].split(",")[0]
            try:
                metrics['clicks'] = int(clicks_part)
            except:
                metrics['clicks'] = 0
                
        if "scrolls=" in details:
            scrolls_part = details.split("scrolls=")[1].split(",")[0]
            try:
                metrics['scrolls'] = int(scrolls_part)
            except:
                metrics['scrolls'] = 0
        
        # Check for screenshot
        metrics['has_screenshot'] = "screenshot=" in details
        
        # Determine success (basic heuristic)
        metrics['success'] = metrics.get('duration', 0) > 10 and (metrics.get('clicks', 0) > 0 or metrics.get('scrolls', 0) > 0)
        
        return metrics
    except Exception as e:
        return None

def analyze_domain_health(domain):
    """Analyze health metrics for a specific domain"""
    log_file = os.path.join(LOG_DIR, f"@{domain}.txt")
    if not os.path.exists(log_file):
        return {
            'domain': domain,
            'total_visits': 0,
            'success_rate': 0,
            'avg_duration': 0,
            'avg_clicks': 0,
            'avg_scrolls': 0,
            'screenshot_rate': 0,
            'last_visit': None,
            'recent_visits': []
        }
    
    now = datetime.now()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)
    
    all_visits = []
    recent_visits = []
    
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                metrics = parse_log_line(line)
                if metrics:
                    visit_time = datetime.fromisoformat(metrics['timestamp'])
                    all_visits.append(metrics)
                    
                    if visit_time >= day_ago:
                        recent_visits.append(metrics)
    except Exception as e:
        print(f"Error reading log for {domain}: {e}")
    
    if not all_visits:
        return {
            'domain': domain,
            'total_visits': 0,
            'success_rate': 0,
            'avg_duration': 0,
            'avg_clicks': 0,
            'avg_scrolls': 0,
            'screenshot_rate': 0,
            'last_visit': None,
            'recent_visits': []
        }
    
    # Calculate metrics
    successful_visits = [v for v in all_visits if v.get('success', False)]
    recent_successful = [v for v in recent_visits if v.get('success', False)]
    
    return {
        'domain': domain,
        'total_visits': len(all_visits),
        'recent_visits_24h': len(recent_visits),
        'success_rate': len(successful_visits) / len(all_visits) if all_visits else 0,
        'recent_success_rate': len(recent_successful) / len(recent_visits) if recent_visits else 0,
        'avg_duration': sum(v.get('duration', 0) for v in successful_visits) / len(successful_visits) if successful_visits else 0,
        'avg_clicks': sum(v.get('clicks', 0) for v in successful_visits) / len(successful_visits) if successful_visits else 0,
        'avg_scrolls': sum(v.get('scrolls', 0) for v in successful_visits) / len(successful_visits) if successful_visits else 0,
        'screenshot_rate': len([v for v in all_visits if v.get('has_screenshot', False)]) / len(all_visits) if all_visits else 0,
        'last_visit': max(v['timestamp'] for v in all_visits) if all_visits else None,
        'proxy_usage': len([v for v in all_visits if v.get('used_proxy', False)]) / len(all_visits) if all_visits else 0
    }

def analyze_proxy_health():
    """Analyze proxy performance across all domains"""
    proxy_stats = defaultdict(lambda: {
        'success_count': 0,
        'fail_count': 0,
        'total_duration': 0,
        'domains_used': set(),
        'last_success': None,
        'last_failure': None
    })
    
    # Scan all log files
    for log_file in glob.glob(os.path.join(LOG_DIR, "@*.txt")):
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    
                    metrics = parse_log_line(line)
                    if not metrics or not metrics.get('used_proxy'):
                        continue
                    
                    proxy = metrics.get('proxy', '(none)')
                    if proxy == '(none)':
                        continue
                    
                    domain = os.path.basename(log_file)[1:-4]  # Remove @ and .txt
                    proxy_stats[proxy]['domains_used'].add(domain)
                    
                    if metrics.get('success', False):
                        proxy_stats[proxy]['success_count'] += 1
                        proxy_stats[proxy]['total_duration'] += metrics.get('duration', 0)
                        proxy_stats[proxy]['last_success'] = metrics['timestamp']
                    else:
                        proxy_stats[proxy]['fail_count'] += 1
                        proxy_stats[proxy]['last_failure'] = metrics['timestamp']
        except Exception as e:
            print(f"Error analyzing proxy health from {log_file}: {e}")
    
    # Convert to serializable format
    result = {}
    for proxy, stats in proxy_stats.items():
        total = stats['success_count'] + stats['fail_count']
        result[proxy] = {
            'success_count': stats['success_count'],
            'fail_count': stats['fail_count'],
            'success_rate': stats['success_count'] / total if total > 0 else 0,
            'avg_duration': stats['total_duration'] / stats['success_count'] if stats['success_count'] > 0 else 0,
            'domains_count': len(stats['domains_used']),
            'domains_used': list(stats['domains_used']),
            'last_success': stats['last_success'],
            'last_failure': stats['last_failure'],
            'is_healthy': (stats['success_count'] / total if total > 0 else 0) >= 0.7
        }
    
    return result

def get_system_health():
    """Get overall system health metrics"""
    os.makedirs(LOG_DIR, exist_ok=True)
    
    # Get all domains
    domains = []
    for log_file in glob.glob(os.path.join(LOG_DIR, "@*.txt")):
        domain = os.path.basename(log_file)[1:-4]  # Remove @ and .txt
        domains.append(domain)
    
    domain_health = {}
    for domain in domains:
        domain_health[domain] = analyze_domain_health(domain)
    
    proxy_health = analyze_proxy_health()
    
    # Calculate overall metrics
    total_visits = sum(d['total_visits'] for d in domain_health.values())
    total_recent = sum(d['recent_visits_24h'] for d in domain_health.values())
    
    if domain_health:
        avg_success_rate = sum(d['success_rate'] for d in domain_health.values()) / len(domain_health)
        avg_recent_success = sum(d['recent_success_rate'] for d in domain_health.values()) / len(domain_health)
    else:
        avg_success_rate = 0
        avg_recent_success = 0
    
    healthy_proxies = len([p for p in proxy_health.values() if p['is_healthy']])
    total_proxies = len(proxy_health)
    
    return {
        'timestamp': datetime.now().isoformat(),
        'summary': {
            'total_domains': len(domains),
            'total_visits_all_time': total_visits,
            'visits_last_24h': total_recent,
            'avg_success_rate': avg_success_rate,
            'recent_success_rate': avg_recent_success,
            'healthy_proxies': healthy_proxies,
            'total_proxies': total_proxies,
            'proxy_health_rate': healthy_proxies / total_proxies if total_proxies > 0 else 0
        },
        'domains': domain_health,
        'proxies': proxy_health
    }

def main():
    """Generate and save health report"""
    health_data = get_system_health()
    save_json(HEALTH_FILE, health_data)
    print(f"Health report generated: {HEALTH_FILE}")
    
    # Print summary
    summary = health_data['summary']
    print(f"Domains: {summary['total_domains']}")
    print(f"Total visits: {summary['total_visits_all_time']}")
    print(f"Recent visits (24h): {summary['visits_last_24h']}")
    print(f"Success rate: {summary['avg_success_rate']:.1%}")
    print(f"Healthy proxies: {summary['healthy_proxies']}/{summary['total_proxies']}")

if __name__ == "__main__":
    main()
