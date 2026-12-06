# Linux environment for the ig-probe measurements (stand-in for the server). Debian + Debian's own Chromium.
# Build:  docker build -t ig-probe -f tools/probes/ig/docker/Dockerfile tools/probes/ig/docker
# Run:    docker run --rm -e CHROMIUM_PATH=/usr/bin/chromium -v "<repo>/tools/probes/ig:/probe" -w /probe ig-probe \
#           python q1a_spotify_headless.py --channel chromium --tag docker_linux
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium fonts-liberation \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir playwright==1.52.0 requests
