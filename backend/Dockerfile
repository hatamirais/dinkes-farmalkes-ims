# syntax=docker/dockerfile:1
# Build from the repository root:
#   docker build -f backend/Dockerfile -t healthcare-ims .
#
# Base image: python:3.13-slim pinned by digest for reproducible builds. To
# refresh it, pull python:3.13-slim, read the new digest from
# `docker inspect --format '{{index .RepoDigests 0}}' python:3.13-slim`, and
# update PYTHON_IMAGE below.
ARG PYTHON_IMAGE=python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

# ─── Stage 1: build wheels (compiler toolchain stays in this stage only) ───
FROM ${PYTHON_IMAGE} AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY backend/requirements.txt /build/requirements.txt

RUN pip wheel --wheel-dir /wheels -r /build/requirements.txt

# ─── Stage 2: runtime image (runtime libraries only, non-root) ─────────────
FROM ${PYTHON_IMAGE} AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    GUNICORN_CMD_ARGS="--control-socket=/run/gunicorn/gunicorn.ctl"

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    --mount=type=bind,from=builder,source=/build/requirements.txt,target=/tmp/requirements.txt \
    pip install --no-index --find-links=/wheels -r /tmp/requirements.txt

# Fixed UID/GID so volume ownership is predictable across hosts.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin app \
    && install -d -m 0700 -o app -g app /run/gunicorn

WORKDIR /app

COPY VERSION /app/VERSION
COPY backend /app/backend

# The application tree stays root-owned and read-only for the app user. Only the
# directories the application writes to are owned by it: collectstatic output,
# the private receiving attachments default, and the public media default.
RUN chmod 0755 /app/backend/entrypoint.sh \
    && mkdir -p /app/backend/staticfiles /app/backend/private_media /app/backend/media \
    && chown app:app /app/backend/staticfiles /app/backend/private_media /app/backend/media

WORKDIR /app/backend

USER 10001:10001

# TCP-level check only (not a full HTTP request) so it doesn't depend on curl/wget being present
# in the image, or on the request's Host header passing Django's ALLOWED_HOSTS check.
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
    CMD python3 -c "import socket; socket.create_connection(('127.0.0.1', 8000), 2).close()" || exit 1

ENTRYPOINT ["/app/backend/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
