# syntax = docker/dockerfile:latest

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS base

ENV PYTHONUNBUFFERED=true
LABEL org.opencontainers.image.source="https://github.com/lanterno/ocw-tracker"
LABEL authors="ahmed.elghareeb@proton.com"

# Create non-root user for improved security
# Reference: https://docs.docker.com/engine/security/security/#user-namespaces
RUN groupadd -r sensei && useradd -r -g sensei sensei

WORKDIR /deps

COPY pyproject.toml uv.lock ./
RUN uv sync --locked

ENV PATH="/deps/.venv/bin:$PATH"

FROM base AS final
USER sensei
WORKDIR /src

COPY --chown=sensei:sensei services ./services

EXPOSE $PORT
