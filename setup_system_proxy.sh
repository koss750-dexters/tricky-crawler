#!/bin/bash

# System-level proxy setup script
# This routes all traffic from the browser through a proxy

PROXY_HOST="proxy.oculus-proxy.com"
PROXY_PORT="31115"
PROXY_USER="oc-30c589bac4aada469fceae8cacdfb35bb79695cfdd8f699efcaeb188745ddffb-country-RU-session-91ee1"
PROXY_PASS="a57qvx0meuli"

echo "Setting up system-level proxy routing..."

# Install required packages
apt-get update
apt-get install -y redsocks iptables-persistent

# Create redsocks configuration
cat > /etc/redsocks.conf << EOF
base {
    log_debug = off;
    log_info = on;
    log = "syslog:daemon";
    daemon = on;
    redirector = iptables;
}

redsocks {
    local_ip = 127.0.0.1;
    local_port = 12345;
    ip = $PROXY_HOST;
    port = $PROXY_PORT;
    type = socks5;
    login = "$PROXY_USER";
    password = "$PROXY_PASS";
}
EOF

# Create iptables rules to redirect traffic
iptables -t nat -A OUTPUT -p tcp --dport 80 -j REDIRECT --to-ports 12345
iptables -t nat -A OUTPUT -p tcp --dport 443 -j REDIRECT --to-ports 12345

# Save iptables rules
iptables-save > /etc/iptables/rules.v4

# Start redsocks
systemctl enable redsocks
systemctl start redsocks

echo "System proxy setup complete!"
echo "All HTTP/HTTPS traffic will now route through the proxy"
echo "To disable: systemctl stop redsocks"

