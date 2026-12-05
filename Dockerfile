# The xippios-mcp host as a container image: every source package of the extra `all`,
# installed from this checkout with uv.lock (the tested set), served over streamable HTTP.
#
#   docker build -t xippios-mcp .
#   docker run --rm -p 8000:8000 \
#     -v "$PWD/host.toml:/etc/xippios-mcp/host.toml:ro" \
#     -e XIPPIOS_MCP_AGRICULTURE_TOKEN \
#     xippios-mcp
#
# The image runs as the non-root user `xippios`, uid and gid 10001, which USER names by
# number so that a Kubernetes runAsNonRoot check can verify it without a runAsUser. It
# reads its config from /etc/xippios-mcp/host.toml, which the operator mounts, and binds
# 0.0.0.0 on port 8000, so every endpoint is remote: give each a bearer. Every token comes
# from the environment by the name the config's token_env gives it; the image holds no
# config, key or token.
# Both images are pinned by digest, the comment above each naming the tag and the day on
# which the tag named that digest. A pull request before each release compares them with
# what python:3.12-slim and uv's newest release name then, and takes the new ones or says
# why it keeps the old.

# python:3.12-slim, 2026-12-05 (Dockerfile comments take a line of their own)
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

# ghcr.io/astral-sh/uv:0.13.13, 2026-12-05, uv's newest release
COPY --from=ghcr.io/astral-sh/uv@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af /uv /usr/local/bin/uv

ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# The dependencies first, in a layer of their own that a change under src/ leaves cached.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --extra all --no-editable --no-install-project

# Then the project itself, installed into the venv rather than linked to src/, so the
# final stage needs the venv alone. uv's empty .venv/.lock goes: it is mode 666, the one
# path in the venv the image's user could write.
COPY README.md LICENSE ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --extra all --no-editable \
    && rm -f /app/.venv/.lock


# python:3.12-slim, 2026-12-05, the same base as the builder's
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# The user exists by name too, so `xippios` resolves inside the container.
RUN groupadd --gid 10001 xippios \
    && useradd --uid 10001 --gid xippios --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin xippios

COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# By number: a runAsNonRoot check cannot verify a named user.
USER 10001:10001
EXPOSE 8000

ENTRYPOINT ["xippios-mcp"]
CMD ["--config", "/etc/xippios-mcp/host.toml", "--http", "--host", "0.0.0.0", "--port", "8000"]
