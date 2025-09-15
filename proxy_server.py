#!/usr/bin/env python3

import socket
import threading
import requests
import time
import sys
import random
import json
from datetime import datetime

class ProxyServer:
    def __init__(self, local_port, upstream_proxies):
        self.local_port = local_port
        self.upstream_proxies = upstream_proxies
        self.running = False
        self.stats = {'requests': 0, 'successful': 0, 'failed': 0}
        
    def get_random_upstream(self):
        """Get a random upstream proxy"""
        return random.choice(self.upstream_proxies)
    
    def start(self):
        self.running = True
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('127.0.0.1', self.local_port))
        server.listen(10)
        
        print(f"Proxy server listening on 127.0.0.1:{self.local_port}")
        print(f"Upstream proxies: {len(self.upstream_proxies)}")
        
        try:
            while self.running:
                client, addr = server.accept()
                threading.Thread(target=self.handle_client, args=(client,), daemon=True).start()
        except Exception as e:
            if self.running:
                print(f"Server error: {e}")
        finally:
            server.close()
    
    def handle_client(self, client):
        try:
            self.stats['requests'] += 1
            
            # Read the HTTP request
            request_data = client.recv(8192)
            if not request_data:
                return
            
            request_str = request_data.decode('utf-8', errors='ignore')
            lines = request_str.split('\r\n')
            
            if not lines:
                return
            
            first_line = lines[0]
            
            if 'CONNECT' in first_line:
                # Handle HTTPS CONNECT
                target = first_line.split(' ')[1]
                
                try:
                    # Test connection through upstream proxy
                    upstream = self.get_random_upstream()
                    proxies = {'http': upstream, 'https': upstream}
                    
                    # Quick test to see if target is reachable
                    test_url = f"https://{target}"
                    response = requests.head(test_url, proxies=proxies, timeout=10)
                    
                    # Send success response
                    client.send(b"HTTP/1.1 200 Connection established\r\n\r\n")
                    self.stats['successful'] += 1
                    
                    # Note: For a full tunnel, you'd relay data between client and upstream
                    # This simplified version just confirms connectivity
                    
                except Exception as e:
                    client.send(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                    self.stats['failed'] += 1
                    print(f"CONNECT failed for {target}: {e}")
            
            elif any(method in first_line for method in ['GET', 'POST', 'PUT', 'DELETE']):
                # Handle regular HTTP requests
                method = first_line.split(' ')[0]
                url = first_line.split(' ')[1]
                
                # Make URL absolute if needed
                if not url.startswith('http'):
                    host_header = None
                    for line in lines:
                        if line.lower().startswith('host:'):
                            host_header = line.split(':', 1)[1].strip()
                            break
                    
                    if host_header:
                        scheme = 'https' if 'ssl' in request_str.lower() else 'http'
                        url = f"{scheme}://{host_header}{url}"
                
                try:
                    # Forward through upstream proxy
                    upstream = self.get_random_upstream()
                    proxies = {'http': upstream, 'https': upstream}
                    
                    if method == 'GET':
                        response = requests.get(url, proxies=proxies, timeout=15)
                    else:
                        response = requests.request(method, url, proxies=proxies, timeout=15)
                    
                    # Build response
                    response_lines = [f"HTTP/1.1 {response.status_code} {response.reason}"]
                    
                    # Add headers
                    for header, value in response.headers.items():
                        if header.lower() not in ['transfer-encoding', 'connection']:
                            response_lines.append(f"{header}: {value}")
                    
                    response_lines.append("Connection: close")
                    response_lines.append("")  # Empty line before body
                    
                    # Send headers
                    headers_str = '\r\n'.join(response_lines) + '\r\n'
                    client.send(headers_str.encode())
                    
                    # Send body
                    client.send(response.content)
                    
                    self.stats['successful'] += 1
                    
                except Exception as e:
                    error_html = f"""HTTP/1.1 502 Bad Gateway\r\n\r\n
                    <html><body><h1>Proxy Error</h1><p>{str(e)}</p></body></html>"""
                    client.send(error_html.encode())
                    self.stats['failed'] += 1
                    print(f"Request failed for {url}: {e}")
        
        except Exception as e:
            print(f"Client handling error: {e}")
        finally:
            try:
                client.close()
            except:
                pass
    
    def stop(self):
        self.running = False
        print(f"Proxy server stats: {self.stats}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 proxy_server.py <local_port> [upstream_proxy_file]")
        print("Example: python3 proxy_server.py 8888 /var/www/proxies.txt")
        sys.exit(1)
    
    local_port = int(sys.argv[1])
    proxy_file = sys.argv[2] if len(sys.argv) > 2 else "/var/www/proxies.txt"
    
    # Load upstream proxies
    try:
        with open(proxy_file, 'r') as f:
            upstream_proxies = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    except Exception as e:
        print(f"Failed to load proxies from {proxy_file}: {e}")
        sys.exit(1)
    
    if not upstream_proxies:
        print("No upstream proxies found")
        sys.exit(1)
    
    print(f"Loaded {len(upstream_proxies)} upstream proxies")
    
    proxy_server = ProxyServer(local_port, upstream_proxies)
    
    try:
        proxy_server.start()
    except KeyboardInterrupt:
        print("\nStopping proxy server...")
        proxy_server.stop()

if __name__ == "__main__":
    main()

