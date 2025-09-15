#!/usr/bin/env python3

import socket
import threading
import requests
import time
import sys
from urllib.parse import urlparse

def create_tunnel(local_port, upstream_proxy_url):
    """Create a simple HTTP tunnel that Chrome can use"""
    
    def handle_request(client_socket, upstream_proxy_url):
        try:
            # Receive the HTTP request
            request = client_socket.recv(4096)
            if not request:
                return
            
            request_str = request.decode('utf-8', errors='ignore')
            lines = request_str.split('\n')
            if not lines:
                return
            
            # Parse the first line
            first_line = lines[0]
            if 'CONNECT' in first_line:
                # Handle CONNECT method for HTTPS
                target = first_line.split(' ')[1]
                host, port = target.split(':')
                
                # Use requests to make the connection through upstream proxy
                try:
                    proxies = {'http': upstream_proxy_url, 'https': upstream_proxy_url}
                    test_url = f"https://{host}:{port}" if port == '443' else f"http://{host}:{port}"
                    
                    # Test if we can reach the target through the proxy
                    response = requests.head(test_url, proxies=proxies, timeout=5)
                    
                    # Send 200 Connection established
                    client_socket.send(b"HTTP/1.1 200 Connection established\r\n\r\n")
                    
                    # For simplicity, close the connection
                    # A full tunnel would relay data back and forth
                    
                except Exception as e:
                    client_socket.send(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            
            else:
                # Handle regular HTTP request
                # Extract URL and method
                method = first_line.split(' ')[0]
                url = first_line.split(' ')[1]
                
                if not url.startswith('http'):
                    # Relative URL, need to construct full URL
                    host_header = None
                    for line in lines:
                        if line.startswith('Host:'):
                            host_header = line.split(':', 1)[1].strip()
                            break
                    
                    if host_header:
                        url = f"http://{host_header}{url}"
                
                # Forward request through upstream proxy
                try:
                    proxies = {'http': upstream_proxy_url, 'https': upstream_proxy_url}
                    
                    if method == 'GET':
                        response = requests.get(url, proxies=proxies, timeout=10)
                    elif method == 'POST':
                        response = requests.post(url, proxies=proxies, timeout=10)
                    else:
                        response = requests.request(method, url, proxies=proxies, timeout=10)
                    
                    # Send response back
                    response_data = f"HTTP/1.1 {response.status_code} {response.reason}\r\n"
                    for header, value in response.headers.items():
                        response_data += f"{header}: {value}\r\n"
                    response_data += "\r\n"
                    
                    client_socket.send(response_data.encode())
                    client_socket.send(response.content)
                    
                except Exception as e:
                    error_response = "HTTP/1.1 502 Bad Gateway\r\n\r\nProxy Error"
                    client_socket.send(error_response.encode())
        
        except Exception as e:
            print(f"Request handling error: {e}")
        finally:
            try:
                client_socket.close()
            except:
                pass
    
    # Start the tunnel server
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', local_port))
    server.listen(10)
    
    print(f"Proxy tunnel running on 127.0.0.1:{local_port}")
    print(f"Forwarding to: {upstream_proxy_url}")
    print("Use Ctrl+C to stop")
    
    try:
        while True:
            client, addr = server.accept()
            threading.Thread(
                target=handle_request, 
                args=(client, upstream_proxy_url), 
                daemon=True
            ).start()
    except KeyboardInterrupt:
        print("\nStopping tunnel...")
    finally:
        server.close()

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 simple_proxy_tunnel.py <local_port> <upstream_proxy_url>")
        print("Example: python3 simple_proxy_tunnel.py 8888 'http://user:pass@proxy.com:8000'")
        sys.exit(1)
    
    local_port = int(sys.argv[1])
    upstream_proxy = sys.argv[2]
    
    create_tunnel(local_port, upstream_proxy)

