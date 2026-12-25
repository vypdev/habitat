FROM node:24.20.0-alpine@sha256:e67514e5d0f6c46656005e1b693b2ec9d52e80b641307de684d4a015ba7a4eaf

WORKDIR /app
COPY --chown=node:node launcher.mjs server.mjs probe.mjs ./
RUN install -d -o node -g node /data

EXPOSE 8099
ENTRYPOINT ["node", "/app/launcher.mjs"]
