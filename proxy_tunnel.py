#!/usr/bin/env python3
"""
Simple proxy tunnel that forwards browser traffic through SOCKS5 proxy
This eliminates the need for browser-level proxy configuration
"""

import socket
import threading
import sys
import time
from urllib.parse import urlparse

class ProxyTunnel:
    def __init__(self, local_port, proxy_host, proxy_port, proxy_user, proxy_pass):
        self.local_port = local_port
        self.proxy_host = proxy_host
        self.proxy_port = proxy_port
        self.proxy_user = proxy_user
        self.proxy_pass = proxy_pass
        self.running = False
        
    def start(self):
        """Start the proxy tunnel server"""
        self.running = True
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('127.0.0.1', self.local_port))
        server_socket.listen(5)
        
        print(f"Proxy tunnel listening on 127.0.0.1:{self.local_port}")
        print(f"Forwarding to {self.proxy_host}:{self.proxy_port}")
        
        try:
            while self.running:
                client_socket, addr = server_socket.accept()
                print(f"New connection from {addr}")
                thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket,)
                )
                thread.daemon = True
                thread.start()
        except KeyboardInterrupt:
            print("Shutting down proxy tunnel...")
        finally:
            server_socket.close()
            self.running = False
    
    def handle_client(self, client_socket):
        """Handle a client connection"""
        try:
            # Connect to SOCKS5 proxy
            proxy_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            proxy_socket.connect((self.proxy_host, self.proxy_port))
            
            # SOCKS5 handshake
            # Version 5, 1 auth method, username/password auth
            proxy_socket.send(b'\x05\x01\x02')
            response = proxy_socket.recv(2)
            
            if response[0] != 5 or response[1] != 2:
                raise Exception("SOCKS5 handshake failed")
            
            # Send credentials
            auth_request = b'\x01' + bytes([len(self.proxy_user)]) + self.proxy_user.encode() + bytes([len(self.proxy_pass)]) + self.proxy_pass.encode()
            proxy_socket.send(auth_request)
            auth_response = proxy_socket.recv(2)
            
            if auth_response[1] != 0:
                raise Exception("SOCKS5 authentication failed")
            
            # Now tunnel the data
            self.tunnel_data(client_socket, proxy_socket)
            
        except Exception as e:
            print(f"Error handling client: {e}")
        finally:
            try:
                client_socket.close()
                proxy_socket.close()
            except:
                pass
    
    def tunnel_data(self, client_socket, proxy_socket):
        """Tunnel data between client and proxy"""
        def forward_data(source, destination):
            try:
                while True:
                    data = source.recv(4096)
                    if not data:
                        break
                    destination.send(data)
            except:
                pass
        
        # Start forwarding threads
        client_to_proxy = threading.Thread(target=forward_data, args=(client_socket, proxy_socket))
        proxy_to_client = threading.Thread(target=forward_data, args=(proxy_socket, client_socket))
        
        client_to_proxy.daemon = True
        proxy_to_client.daemon = True
        
        client_to_proxy.start()
        proxy_to_client.start()
        
        # Wait for either thread to finish
        client_to_proxy.join()
        proxy_to_client.join()

def main():
    if len(sys.argv) != 6:
        print("Usage: python3 proxy_tunnel.py <local_port> <proxy_host> <proxy_port> <proxy_user> <proxy_pass>")
        sys.exit(1)
    
    local_port = int(sys.argv[1])
    proxy_host = sys.argv[2]
    proxy_port = int(sys.argv[3])
    proxy_user = sys.argv[4]
    proxy_pass = sys.argv[5]
    
    tunnel = ProxyTunnel(local_port, proxy_host, proxy_port, proxy_user, proxy_pass)
    tunnel.start()

if __name__ == "__main__":
    main()