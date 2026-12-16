# Image for the coding agent. It runs in its own container on a closed network.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends nodejs npm ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g @anthropic-ai/claude-code \
 && pip install --no-cache-dir pytest \
 && useradd -m agent

# No git, no GitHub token, no SSH keys: the agent only edits files and runs tests.
USER agent
WORKDIR /work
