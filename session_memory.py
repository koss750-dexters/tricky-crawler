#!/usr/bin/env python3

import json
import os
import time
import random
from datetime import datetime, timedelta

BASE_DIR = "/var/www"
MEMORY_FILE = os.path.join(BASE_DIR, "session_memory.json")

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

def domain_from_url(url: str) -> str:
    return url.replace("https://", "").replace("http://", "").split("/")[0]

def update_session_memory(url: str, visit_data: dict):
    """Update session memory with visit information"""
    domain = domain_from_url(url)
    memory = load_json(MEMORY_FILE, {})
    
    if domain not in memory:
        memory[domain] = {
            'first_visit': datetime.now().isoformat(),
            'visit_count': 0,
            'total_time': 0,
            'visited_urls': [],
            'favorite_pages': {},
            'typical_duration': 0,
            'last_visit': None,
            'user_agent_history': [],
            'viewport_sizes': []
        }
    
    site_memory = memory[domain]
    
    # Update visit statistics
    site_memory['visit_count'] += 1
    site_memory['total_time'] += visit_data.get('duration', 0)
    site_memory['last_visit'] = datetime.now().isoformat()
    site_memory['typical_duration'] = site_memory['total_time'] / site_memory['visit_count']
    
    # Track visited URLs
    current_url = visit_data.get('final_url', url)
    if current_url not in site_memory['visited_urls']:
        site_memory['visited_urls'].append(current_url)
    
    # Keep only last 20 URLs to prevent memory bloat
    site_memory['visited_urls'] = site_memory['visited_urls'][-20:]
    
    # Track favorite pages (pages visited multiple times)
    page_path = current_url.replace(f"https://{domain}", "").replace(f"http://{domain}", "")
    if not page_path or page_path == "/":
        page_path = "/"
    
    site_memory['favorite_pages'][page_path] = site_memory['favorite_pages'].get(page_path, 0) + 1
    
    # Track user agent and viewport diversity
    if 'user_agent' in visit_data and visit_data['user_agent'] not in site_memory['user_agent_history']:
        site_memory['user_agent_history'].append(visit_data['user_agent'])
        site_memory['user_agent_history'] = site_memory['user_agent_history'][-5:]  # Keep last 5
    
    if 'viewport_size' in visit_data and visit_data['viewport_size'] not in site_memory['viewport_sizes']:
        site_memory['viewport_sizes'].append(visit_data['viewport_size'])
        site_memory['viewport_sizes'] = site_memory['viewport_sizes'][-5:]  # Keep last 5
    
    save_json(MEMORY_FILE, memory)

def get_returning_visitor_behavior(url: str) -> dict:
    """Get behavior modifications for returning visitors"""
    domain = domain_from_url(url)
    memory = load_json(MEMORY_FILE, {})
    
    if domain not in memory:
        return {'is_returning': False}
    
    site_memory = memory[domain]
    
    # Determine if this should be a returning visitor (30% chance after first visit)
    if site_memory['visit_count'] > 0 and random.random() < 0.3:
        
        # Get favorite pages (sorted by visit frequency)
        favorite_pages = sorted(
            site_memory['favorite_pages'].items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        # Calculate behavior modifications
        return {
            'is_returning': True,
            'visit_count': site_memory['visit_count'],
            'typical_duration': site_memory['typical_duration'],
            'favorite_pages': [page[0] for page in favorite_pages[:5]],  # Top 5 favorite pages
            'last_visit_days_ago': _days_since_last_visit(site_memory['last_visit']),
            'session_duration_multiplier': _get_returning_duration_multiplier(site_memory),
            'skip_homepage_probability': min(0.4, site_memory['visit_count'] * 0.1),  # Up to 40%
            'direct_navigation_urls': _get_direct_navigation_urls(site_memory),
            'preferred_user_agent': site_memory['user_agent_history'][-1] if site_memory['user_agent_history'] else None,
            'preferred_viewport': site_memory['viewport_sizes'][-1] if site_memory['viewport_sizes'] else None
        }
    
    return {'is_returning': False}

def _days_since_last_visit(last_visit_iso: str) -> int:
    try:
        last_visit = datetime.fromisoformat(last_visit_iso)
        return (datetime.now() - last_visit).days
    except:
        return 0

def _get_returning_duration_multiplier(site_memory: dict) -> float:
    """Returning visitors often spend less time (they know what they're looking for)"""
    visit_count = site_memory['visit_count']
    
    if visit_count <= 2:
        return random.uniform(0.8, 1.0)  # Slightly shorter
    elif visit_count <= 5:
        return random.uniform(0.6, 0.9)  # Moderately shorter
    else:
        return random.uniform(0.4, 0.8)  # Much shorter (frequent visitors)

def _get_direct_navigation_urls(site_memory: dict) -> list:
    """Get URLs that returning visitors might navigate to directly"""
    visited_urls = site_memory['visited_urls']
    favorite_pages = site_memory['favorite_pages']
    
    # Combine frequently visited pages with recent URLs
    direct_urls = []
    
    # Add favorite pages as full URLs
    domain = None
    for url in visited_urls:
        if domain is None:
            domain = domain_from_url(url)
        break
    
    if domain:
        for page_path, count in favorite_pages.items():
            if count >= 2 and page_path != "/":  # Skip homepage, visited at least twice
                full_url = f"https://{domain}{page_path}"
                direct_urls.append(full_url)
    
    # Add some recent non-homepage URLs
    for url in visited_urls[-5:]:
        if not url.endswith("/") or "/" in url.replace("https://", "").replace("http://", "")[len(domain):]:
            if url not in direct_urls:
                direct_urls.append(url)
    
    return direct_urls[:3]  # Return top 3 candidates

def should_simulate_device_switch(site_memory: dict) -> dict:
    """Simulate user switching devices (different viewport/user agent)"""
    if len(site_memory.get('viewport_sizes', [])) > 1 and random.random() < 0.2:  # 20% chance
        # Use a different viewport from history
        used_viewports = site_memory['viewport_sizes']
        return {
            'switch_device': True,
            'avoid_viewports': used_viewports[-2:],  # Avoid last 2 used
            'prefer_mobile': 'mobile' in str(used_viewports).lower()
        }
    
    return {'switch_device': False}

def get_memory_stats() -> dict:
    """Get statistics about session memory"""
    memory = load_json(MEMORY_FILE, {})
    
    if not memory:
        return {'domains': 0, 'total_visits': 0, 'avg_visits_per_domain': 0}
    
    total_visits = sum(domain_data['visit_count'] for domain_data in memory.values())
    
    return {
        'domains': len(memory),
        'total_visits': total_visits,
        'avg_visits_per_domain': total_visits / len(memory) if memory else 0,
        'domains_with_multiple_visits': len([d for d in memory.values() if d['visit_count'] > 1]),
        'most_visited_domain': max(memory.items(), key=lambda x: x[1]['visit_count'])[0] if memory else None
    }

def main():
    """CLI interface for session memory management"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Session Memory Manager")
    parser.add_argument("--stats", action="store_true", help="Show memory statistics")
    parser.add_argument("--domain", help="Show memory for specific domain")
    parser.add_argument("--clear", action="store_true", help="Clear all session memory")
    parser.add_argument("--test-returning", help="Test returning visitor behavior for URL")
    
    args = parser.parse_args()
    
    if args.stats:
        stats = get_memory_stats()
        print(f"Session Memory Statistics:")
        print(f"  Domains tracked: {stats['domains']}")
        print(f"  Total visits: {stats['total_visits']}")
        print(f"  Average visits per domain: {stats['avg_visits_per_domain']:.1f}")
        print(f"  Domains with multiple visits: {stats['domains_with_multiple_visits']}")
        if stats['most_visited_domain']:
            print(f"  Most visited domain: {stats['most_visited_domain']}")
    
    elif args.domain:
        memory = load_json(MEMORY_FILE, {})
        domain = domain_from_url(args.domain) if args.domain.startswith('http') else args.domain
        
        if domain in memory:
            site_mem = memory[domain]
            print(f"Memory for {domain}:")
            print(f"  Visits: {site_mem['visit_count']}")
            print(f"  First visit: {site_mem['first_visit']}")
            print(f"  Last visit: {site_mem['last_visit']}")
            print(f"  Typical duration: {site_mem['typical_duration']:.1f}s")
            print(f"  Visited URLs: {len(site_mem['visited_urls'])}")
            print(f"  Favorite pages: {len(site_mem['favorite_pages'])}")
        else:
            print(f"No memory found for domain: {domain}")
    
    elif args.clear:
        if input("Clear all session memory? (y/N): ").lower() == 'y':
            save_json(MEMORY_FILE, {})
            print("Session memory cleared.")
    
    elif args.test_returning:
        behavior = get_returning_visitor_behavior(args.test_returning)
        print(f"Returning visitor behavior for {args.test_returning}:")
        print(json.dumps(behavior, indent=2))
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()


