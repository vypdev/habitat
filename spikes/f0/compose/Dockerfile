FROM node:24.20.0-alpine@sha256:e67514e5d0f6c46656005e1b693b2ec9d52e80b641307de684d4a015ba7a4eaf

RUN apk add --no-cache \
      bubblewrap=0.12.0-r0 \
      curl=8.23.0-r0 \
      python3=3.14.11-r0 \
    && npm install --global --no-audit --no-fund @openai/codex@0.180.0-alpha.5.1 \
    && mkdir -p /var/lib/codex \
    && chown node:node /var/lib/codex

WORKDIR /workspace
USER 1000:1000

ENTRYPOINT ["node", "/workspace/security_denial_probe.mjs"]
