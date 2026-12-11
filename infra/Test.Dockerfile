FROM node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070 AS nodejs
FROM python:3.13.7-slim-trixie@sha256:5f55cdf0c5d9dc1a415637a5ccc4a9e18663ad203673173b8cda8f8dcacef689
RUN apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config libpcre2-dev \
    libffi-dev libpq-dev ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=nodejs /usr/local /opt/node
ENV PATH="/opt/node/bin:${PATH}"
WORKDIR /app
RUN pip install --no-cache-dir uv==0.8.13
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN mkdir -p data
CMD [".venv/bin/python", "-m", "pytest", "-q", "--junitxml=/tmp/junit.xml", "bookmarks/tests"]
