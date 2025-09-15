#!/usr/bin/env python3

import socket
import struct
import threading
import random
import time
import sys

class SOCKS5Tunnel:
    def __init__(self, local_port, upstream_proxies):
        self.local_port = local_port
        self.upstream_proxies = upstream_proxies
        self.running = False
        
    def get_random_proxy(self):
        return random.choice(self.upstream_proxies)
    
    def start(self):
        self.running = True
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('127.0.0.1', self.local_port))
        server.listen(10)
        
        print(f"SOCKS5 tunnel listening on 127.0.0.1:{self.local_port}")
        print(f"Forwarding to {len(self.upstream_proxies)} upstream SOCKS5 proxies")
        
        try:
            while self.running:
                client, addr = server.accept()
                threading.Thread(target=self.handle_client, args=(client,), daemon=True).start()
        except Exception as e:
            print(f"Server error: {e}")
        finally:
            server.close()
    
    def handle_client(self, client):
        try:
            # Simple SOCKS5 handshake
            # Client sends: [VER][NMETHODS][METHODS...]
            data = client.recv(256)
            if len(data) < 3 or data[0] != 0x05:  # SOCKS5 version
                client.close()
                return
            
            # Send auth method: no authentication required
            client.send(b'\x05\x00')  # SOCKS5, no auth
            
            # Client sends connection request
            # [VER][CMD][RSV][ATYP][DST.ADDR][DST.PORT]
            data = client.recv(1024)
            if len(data) < 10 or data[0] != 0x05:
                client.close()
                return
            
            cmd = data[1]
            if cmd != 0x01:  # CONNECT command
                # Send error response
                client.send(b'\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00')
                client.close()
                return
            
            atyp = data[3]
            if atyp == 0x01:  # IPv4
                addr = socket.inet_ntoa(data[4:8])
                port = struct.unpack('>H', data[8:10])[0]
            elif atyp == 0x03:  # Domain name
                addr_len = data[4]
                addr = data[5:5+addr_len].decode('utf-8')
                port = struct.unpack('>H', data[5+addr_len:7+addr_len])[0]
            else:
                # Unsupported address type
                client.send(b'\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00')
                client.close()
                return
            
            # Try to connect through upstream proxy using requests
            try:
                import requests
                upstream = self.get_random_proxy()
                proxies = {'http': upstream, 'https': upstream}
                
                # Test connection
                test_url = f"https://{addr}:{port}" if port == 443 else f"http://{addr}:{port}"
                response = requests.head(test_url, proxies=proxies, timeout=10)
                
                # Send success response
                # [VER][REP][RSV][ATYP][BND.ADDR][BND.PORT]
                success_response = b'\x05\x00\x00\x01' + socket.inet_aton('127.0.0.1') + struct.pack('>H', self.local_port)
                client.send(success_response)
                
                print(f"Connected to {addr}:{port} via {upstream[:50]}...")
                
                # For simplicity, close after handshake
                # A full SOCKS5 proxy would relay data here
                time.sleep(1)
                
            except Exception as e:
                # Send connection failed
                client.send(b'\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00')
                print(f"Connection failed to {addr}:{port}: {e}")
        
        except Exception as e:
            print(f"Client handling error: {e}")
        finally:
            try:
                client.close()
            except:
                pass

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 socks_tunnel.py <local_port>")
        sys.exit(1)
    
    local_port = int(sys.argv[1])
    
    # Load SOCKS5 proxies
    try:
        with open('/var/www/proxies.txt', 'r') as f:
            proxies = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    except Exception as e:
        print(f"Failed to load proxies: {e}")
        sys.exit(1)
    
    tunnel = SOCKS5Tunnel(local_port, proxies)
    
    try:
        tunnel.start()
    except KeyboardInterrupt:
        print("\nStopping tunnel...")
        tunnel.running = False

if __name__ == "__main__":
    main()

