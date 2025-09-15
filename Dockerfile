FROM ubuntu:22.04

# Install dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    curl \
    wget \
    chromium-browser \
    chromium-chromedriver \
    firefox \
    && rm -rf /var/lib/apt/lists/*

# Install geckodriver separately
RUN wget -O /tmp/geckodriver.tar.gz https://github.com/mozilla/geckodriver/releases/download/v0.34.0/geckodriver-v0.34.0-linux64.tar.gz && \
    tar -xzf /tmp/geckodriver.tar.gz -C /usr/local/bin/ && \
    chmod +x /usr/local/bin/geckodriver && \
    rm /tmp/geckodriver.tar.gz

# Install Python packages
RUN pip3 install selenium requests flask

# Copy our scripts
COPY . /app
WORKDIR /app

# Set up proxy environment variables
ENV HTTP_PROXY=""
ENV HTTPS_PROXY=""
ENV http_proxy=""
ENV https_proxy=""

# Create entrypoint script
RUN echo '#!/bin/bash\n\
echo "=== Browser Container Starting ==="\n\
echo "Container ID: $(hostname)"\n\
if [ ! -z "$PROXY_URL" ]; then\n\
    echo "Setting up proxy: $PROXY_URL"\n\
    export HTTP_PROXY="$PROXY_URL"\n\
    export HTTPS_PROXY="$PROXY_URL"\n\
    export http_proxy="$PROXY_URL"\n\
    export https_proxy="$PROXY_URL"\n\
    echo "Proxy environment set"\n\
    # Test proxy connection\n\
    curl -s --max-time 10 https://httpbin.org/ip || echo "Proxy test failed"\n\
else\n\
    echo "No proxy configured - using direct connection"\n\
fi\n\
echo "Starting browser session..."\n\
exec "$@"' > /usr/local/bin/container-entrypoint.sh && chmod +x /usr/local/bin/container-entrypoint.sh

# Default command
CMD ["/usr/local/bin/container-entrypoint.sh", "python3", "human_browser.py"]
