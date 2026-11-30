# syntax = docker/dockerfile:latest

# bun is the package manager (bun.lock is the lockfile), but the Qwik/Vite dev
# server itself runs on node -- `node_modules/.bin/vite` has a node shebang and
# some deps (sharp) want a Node-API v9 runtime, per package.json "engines".
# So: node base image, with the bun binary grafted in for installs.
FROM oven/bun:1 AS bun

FROM node:24-slim AS dev

LABEL org.opencontainers.image.source="https://github.com/lanterno/classophile"

COPY --from=bun /usr/local/bin/bun /usr/local/bin/bun

# uid 1000, matching the typical host user, so bind-mounted files stay writable
WORKDIR /app
RUN chown node:node /app
USER node

COPY --chown=node:node package.json bun.lock ./
RUN bun install --frozen-lockfile

COPY --chown=node:node . .

EXPOSE 6001

# --host binds 0.0.0.0 so the port is reachable from outside the container.
# The port itself comes from vite.config.ts (server.port).
CMD ["bun", "run", "dev", "--host", "0.0.0.0"]
